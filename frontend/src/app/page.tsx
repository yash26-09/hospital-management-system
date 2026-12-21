import { redirect } from "next/navigation";

export default function Home() {
  // The dashboard is the clinic's home screen while the Casepaper Ledger is
  // hidden (its code is kept in app/(app)/_casepapers).
  redirect("/dashboard");
}
