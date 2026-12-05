"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
export default function ProtectedRoute({children}:{children:React.ReactNode}){
 const {user,loading}=useAuth(); const router=useRouter();
 useEffect(()=>{if(!loading&&!user)router.replace("/login");},[loading,user,router]);
 if(loading||!user)return <main className="page-shell"><p className="muted">Checking your session…</p></main>;
 return <>{children}</>;
}
