"""Local, evidence-first NLP service. No document content leaves this process."""
from __future__ import annotations
import re
from collections import Counter
from pathlib import Path
from typing import Any
import fitz
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity
from nltk.stem import PorterStemmer, WordNetLemmatizer

app = FastAPI(title="ScholarScope NLP", version="1.0.0")
stemmer, lemmatizer = PorterStemmer(), WordNetLemmatizer()
try:
    import spacy
    NLP = spacy.load("en_core_web_sm")
except Exception: NLP = None

class ExtractRequest(BaseModel): path: str; document_id: str = ""
class TextRequest(BaseModel): text: str = Field(min_length=1, max_length=100_000)
class SearchChunk(BaseModel): document_id: str; document_title: str; page_number: int; content: str; section_heading: str|None = None
class SearchRequest(BaseModel): query: str; chunks: list[SearchChunk]; limit: int = Field(default=5, ge=1, le=30)
class AskRequest(SearchRequest): question: str|None = None
class CompareRequest(BaseModel): documents: list[dict[str, Any]]

def words(text: str) -> list[str]: return re.findall(r"[A-Za-z][A-Za-z'-]*", text.lower())
def sentences(text: str) -> list[str]: return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if len(x.strip()) > 20]
def chunks_for_page(text: str, size: int=220, overlap: int=35) -> list[str]:
    tokens=text.split(); result=[]
    for start in range(0, len(tokens), max(1,size-overlap)):
        piece=" ".join(tokens[start:start+size])
        if piece: result.append(piece)
        if start+size>=len(tokens): break
    return result
def safe_lemma(token: str) -> str:
    try: return lemmatizer.lemmatize(token)
    except LookupError: return token
def keyword_scores(text: str, limit: int=15) -> list[dict[str, Any]]:
    corpus=words(text); grams=[]
    for n in (1,2,3): grams += [" ".join(corpus[i:i+n]) for i in range(len(corpus)-n+1) if not all(w in ENGLISH_STOP_WORDS for w in corpus[i:i+n])]
    return [{"term":term,"frequency":count} for term,count in Counter(grams).most_common(limit)]

@app.get("/health")
def health(): return {"status":"ok", "spacyModelLoaded": NLP is not None, "engine":"local-tfidf"}

@app.post("/nlp/v1/extract")
def extract(request: ExtractRequest):
    path=Path(request.path)
    if not path.is_file(): raise HTTPException(404,"PDF file not found")
    if path.suffix.lower() != ".pdf": raise HTTPException(400,"Only PDF files are supported")
    try:
        pdf=fitz.open(path)
        if pdf.needs_pass: raise HTTPException(400,"Password-protected PDFs are not supported")
        pages=[]; all_text=[]
        for number,page in enumerate(pdf, start=1):
            text=page.get_text("text").strip(); all_text.append(text)
            for index,content in enumerate(chunks_for_page(text)):
                pages.append({"documentId":request.document_id,"pageNumber":number,"chunkIndex":index,"sectionHeading":None,"content":content,"tokenCount":len(words(content))})
        text="\n".join(all_text); metadata=pdf.metadata or {}; pdf.close()
        title=metadata.get("title") or next((line for line in text.splitlines() if 8 < len(line)<180), path.stem)
        return {"title":title.strip(),"pageCount":len(all_text),"chunks":pages,"abstract":extract_abstract(text),"keywords":keyword_scores(text),"scanWarning":len(words(text))<30}
    except HTTPException: raise
    except Exception as exc: raise HTTPException(422, f"Unable to extract PDF: {exc}")

def extract_abstract(text: str) -> str:
    match=re.search(r"\babstract\b\s*[:.]?\s*(.{80,1800}?)(?=\n\s*(?:1\.?\s*)?(?:introduction|keywords)\b|\n\n)",text,re.I|re.S)
    return re.sub(r"\s+"," ",match.group(1)).strip() if match else ""

@app.post("/nlp/v1/preprocess")
def preprocess(request: TextRequest):
    raw=words(request.text); filtered=[w for w in raw if w not in ENGLISH_STOP_WORDS]
    return {"sentences":sentences(request.text),"tokens":raw,"withoutStopWords":filtered,"stems":[stemmer.stem(w) for w in filtered],"lemmas":[safe_lemma(w) for w in filtered],"tokenCount":len(raw)}

@app.post("/nlp/v1/search")
def search(request: SearchRequest):
    if not request.chunks: return []
    texts=[x.content for x in request.chunks]
    vectorizer=TfidfVectorizer(stop_words="english", ngram_range=(1,2), sublinear_tf=True)
    try: matrix=vectorizer.fit_transform(texts+[request.query]); scores=cosine_similarity(matrix[-1],matrix[:-1]).flatten()
    except ValueError: return []
    ranked=sorted(enumerate(scores),key=lambda pair:pair[1],reverse=True)[:request.limit]
    return [{**request.chunks[i].model_dump(),"score":round(float(score),5)} for i,score in ranked if score>0]

@app.post("/nlp/v1/question-answer")
def question_answer(request: AskRequest):
    query=request.question or request.query
    hits=search(SearchRequest(query=query,chunks=request.chunks,limit=request.limit))
    if not hits: return {"answer":"I could not find supporting information in the uploaded documents.","sources":[]}
    query_terms=set(words(query)); candidates=[]
    for hit in hits:
        for sentence in sentences(hit["content"]):
            overlap=len(query_terms & set(words(sentence))); candidates.append((overlap+hit["score"],sentence,hit))
    candidates.sort(key=lambda x:x[0],reverse=True)
    selected=candidates[:3]
    answer=" ".join(x[1] for x in selected) or "I found relevant passages, but not a complete answer."
    sources=[]; seen=set()
    for _,_,hit in selected:
        key=(hit["document_id"],hit["page_number"],hit["content"][:80])
        if key not in seen: sources.append(hit); seen.add(key)
    return {"answer":answer,"sources":sources,"grounded":True}

@app.post("/nlp/v1/summarize")
def summarize(request: TextRequest):
    ss=sentences(request.text); frequency=Counter(w for w in words(request.text) if w not in ENGLISH_STOP_WORDS)
    ranked=sorted(enumerate(ss),key=lambda pair:sum(frequency[w] for w in words(pair[1])),reverse=True)[:5]
    return {"summary":" ".join(sentence for _,sentence in sorted(ranked)),"method":"frequency-weighted extractive, local"}

@app.post("/nlp/v1/keywords")
def keywords(request: TextRequest): return {"keywords":keyword_scores(request.text)}

@app.post("/nlp/v1/analyze")
def analyze(request: TextRequest):
    base=preprocess(request); token_list=base["tokens"]
    ngrams={str(n):[" ".join(token_list[i:i+n]) for i in range(min(len(token_list)-n+1,30))] for n in (1,2,3)}
    entities=[]; pos=[]
    if NLP:
        doc=NLP(request.text); entities=[{"text":e.text,"label":e.label_} for e in doc.ents]; pos=[{"token":t.text,"tag":t.tag_,"pos":t.pos_} for t in doc if not t.is_space]
    else:
        entities=[{"text":x,"label":"PROPER_NOUN_CANDIDATE"} for x in re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*",request.text)]
        pos=[{"token":w,"tag":"UNAVAILABLE","pos":"spaCy model not installed"} for w in token_list]
    return {**base,"ngrams":ngrams,"keywords":keyword_scores(request.text),"entities":entities,"posTags":pos,"notes":"POS/NER use spaCy when en_core_web_sm is installed; fallback is labelled explicitly."}

@app.post("/nlp/v1/compare")
def compare(request: CompareRequest):
    if len(request.documents)<2: raise HTTPException(400,"Provide at least two documents")
    rows=[]
    for doc in request.documents:
        text=doc.get("text",""); rows.append({"documentId":doc.get("id"),"title":doc.get("title","Untitled"),"keywords":keyword_scores(text,8),"summary":summarize(TextRequest(text=text))["summary"]})
    return {"documents":rows,"limitation":"Comparison is extractive. Claims need review against the supplied passages."}
