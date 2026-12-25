import { redirect } from "next/navigation";

/** The dashboard is gone; old bookmarks land on the home page. */
export default function DashboardPage() {
  redirect("/patients");
}
