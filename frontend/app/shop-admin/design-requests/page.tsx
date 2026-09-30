import type { Metadata } from "next";
import { DesignAdmin } from "@/components/design-admin";
export const metadata:Metadata={title:"Design requests · Shop Admin",robots:{index:false,follow:false}};
export default function Page(){return <DesignAdmin/>}
