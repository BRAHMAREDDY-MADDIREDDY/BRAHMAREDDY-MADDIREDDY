export async function call(path,options={},fetcher=globalThis.fetch){
 const response=await fetcher(path,options);
 if(!response.ok){let detail="";try{const data=await response.json();if(typeof data.detail==="string")detail=data.detail}catch{}throw new Error(detail||"Request failed ("+response.status+"). Please try again.")}
 return response.json();
}
export const searchRequest=(query,device,signal,fetcher)=>call("/api/search",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({query:query.trim(),device:device||null}),signal},fetcher);
export const feedbackRequest=(request_id,helpful,fetcher)=>call("/api/feedback",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({request_id,helpful})},fetcher);
export const fetchMetrics=(fetcher)=>call("/api/metrics",{},fetcher);
