from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_preprocess_real_operations():
    result=client.post('/nlp/v1/preprocess',json={'text':'Researchers are analysing datasets quickly.'})
    assert result.status_code==200
    assert 'research' in result.json()['stems']
def test_grounded_qa_returns_source():
    payload={'query':'Which dataset was used?','chunks':[{'document_id':'a','document_title':'Paper','page_number':2,'content':'The experiment used the MNIST dataset for image classification.'}]}
    result=client.post('/nlp/v1/question-answer',json=payload)
    assert result.status_code==200 and result.json()['sources'][0]['page_number']==2
