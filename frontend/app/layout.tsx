"use client";
import { AuthProvider } from "@/context/AuthContext";
import Navbar from "@/components/ui/Navbar";
import "./globals.css";
export default function RootLayout({children}:{children:React.ReactNode}){
 return <html lang="en"><body><AuthProvider><Navbar/>{children}</AuthProvider></body></html>;
}
