const api=process.env.NEXT_PUBLIC_API_URL??"http://localhost:8000/api/v1";
export async function cartRequest<T=unknown>(path:string,init:RequestInit={}):Promise<T>{
 let token=localStorage.getItem("printeze-cart-token");
 if(!token){const r=await fetch(`${api}/carts`,{method:"POST"});if(!r.ok)throw new Error("Unable to start your cart.");const data=await r.json();token=data.token;localStorage.setItem("printeze-cart-token",token!);}
 const csrf=sessionStorage.getItem("printeze-csrf")??"";
 const response=await fetch(`${api}${path}`,{...init,credentials:"include",headers:{"Content-Type":"application/json","X-Cart-Token":token!,...(csrf?{"X-CSRF-Token":csrf}:{}),...init.headers}});
 if(!response.ok){const data=await response.json();throw new Error(data.error?.message??"Your cart could not be updated.");}
 return (response.status===204?null:await response.json()) as T;
}
