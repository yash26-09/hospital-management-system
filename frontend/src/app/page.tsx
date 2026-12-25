import { redirect } from "next/navigation";

export default function Home() {
  // Finding a patient is where every visit starts.
  redirect("/patients");
}
