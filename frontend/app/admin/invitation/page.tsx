import {StaffInvitation} from "@/components/admin/staff-invitation";
export default async function Page({searchParams}:{searchParams:Promise<{token?:string}>}){const {token}=await searchParams;return <StaffInvitation token={token??""}/>;}
