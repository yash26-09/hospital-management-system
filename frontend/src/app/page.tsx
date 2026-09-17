import { redirect } from "next/navigation";

export default function Home() {
  // The ledger is the clinic's home screen.
  redirect("/casepapers");
}
