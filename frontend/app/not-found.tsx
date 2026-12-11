import Link from "next/link";
export default function NotFound() {
  return (
    <div className="state">
      <h1>Record not found.</h1>
      <p>This archive has no page at that address.</p>
      <Link href="/">Return to Overview</Link>
    </div>
  );
}
