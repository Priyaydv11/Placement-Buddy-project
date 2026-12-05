"use client";
import { createContext, useState, useEffect, useContext, ReactNode } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { User, AuthContextType } from "@/types/auth";
const AuthContext = createContext<AuthContextType | undefined>(undefined);
export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user,setUser]=useState<User|null>(null);
  const [loading,setLoading]=useState(true);
  const router=useRouter();
  useEffect(()=>{try{const raw=localStorage.getItem("placementbuddy_user");if(raw)setUser(JSON.parse(raw));}catch{localStorage.removeItem("placementbuddy_user");}finally{setLoading(false);}},[]);
  const login=async(email:string,password:string)=>{
    const res=await api.post("/auth/login",{email,password});
    const logged={email:res.data.user.email,username:res.data.user.username,token:res.data.access_token};
    localStorage.setItem("placementbuddy_user",JSON.stringify(logged));setUser(logged);router.push("/dashboard");
  };
  const registerUser=async(username:string,email:string,password:string)=>{
    await api.post("/auth/register",{username,email,password});
    await login(email,password);
  };
  const logout=()=>{localStorage.removeItem("placementbuddy_user");setUser(null);router.push("/");};
  return <AuthContext.Provider value={{user,login,logout,isAuthenticated:!!user,registerUser,loading}}>{children}</AuthContext.Provider>;
};
export const useAuth=()=>{const value=useContext(AuthContext);if(!value)throw new Error("useAuth must be used within AuthProvider");return value;};
