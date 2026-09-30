import type { Metadata } from "next";
import { DesignRequestStatus } from "@/components/design-request-status";
export const metadata:Metadata={title:"Design request",robots:{index:false,follow:false}};
export default async function Page({params}:{params:Promise<{reference:string}>}){const {reference}=await params;return <DesignRequestStatus reference={reference}/>}
