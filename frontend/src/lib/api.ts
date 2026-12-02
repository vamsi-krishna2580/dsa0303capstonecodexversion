const API = import.meta.env.VITE_API_URL || 'http://localhost:8080/api/v1';
export const token = () => localStorage.getItem('token');
export async function request<T>(path:string, init:RequestInit = {}):Promise<T> {
 const headers = new Headers(init.headers); if (token()) headers.set('Authorization', `Bearer ${token()}`);
 if (!(init.body instanceof FormData)) headers.set('Content-Type','application/json');
 const response = await fetch(`${API}${path}`, {...init, headers});
 if (!response.ok) throw new Error((await response.json().catch(()=>({message:'Request failed'}))).message || 'Request failed');
 return response.status === 204 ? undefined as T : response.json();
}
