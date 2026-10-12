import { AccountTokenFlow } from "@/components/account/account-token-flow";

export default async function ResetPasswordPage({ searchParams }: { searchParams: Promise<{ token?: string }> }) {
  const { token } = await searchParams;
  return <main className="account-route section"><div className="wrap"><AccountTokenFlow mode="reset" token={token}/></div></main>;
}
