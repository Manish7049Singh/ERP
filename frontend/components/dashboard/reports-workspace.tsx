"use client";

import { useState, type FormEvent } from "react";
import { Download } from "lucide-react";
import { ApiListPage, type RecordRow } from "@/components/shared/api-list-page";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/lib/api";

const academicReports = [
  { label: "Campus summary", url: "/reports/summary", student: false },
  { label: "Student attendance", url: "/reports/attendance", student: true },
  { label: "Student result", url: "/reports/result", student: true },
  { label: "Top performers", url: "/reports/top-performers", student: false },
];

function downloadCsv(stem: string, rows: RecordRow[]) {
  const keys = Object.keys(rows[0] ?? {});
  const quote = (value: unknown) => {
    const text = String(value ?? "");
    const safe = typeof value === "string" && /^[=+\-@\t\r\n]/.test(text.trimStart()) ? "'" + text : text;
    return '"' + safe.replaceAll('"', '""') + '"';
  };
  const csv = [keys.map(quote), ...rows.map((row) => keys.map((key) => quote(row[key])))].map((line) => line.join(",")).join("\r\n");
  const link = document.createElement("a");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  link.href = url;
  link.download = `${stem}.csv`;
  link.click();
  URL.revokeObjectURL(url);
}

export function ReportsWorkspace({ finance = false }: { finance?: boolean }) {
  const [selected, setSelected] = useState(0);
  const [studentId, setStudentId] = useState("");
  const [request, setRequest] = useState({ url: finance ? "/dashboard/accountant" : academicReports[0].url, run: 0 });
  function openReport(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const report = academicReports[selected];
    const url = report.student ? `${report.url}/${encodeURIComponent(studentId)}` : report.url;
    setRequest(({ run }) => ({ url, run: run + 1 }));
  }

  return <div className="space-y-5">
    {!finance && <form className="flex flex-wrap items-end gap-3 rounded-xl border bg-card p-4" onSubmit={openReport}>
      <div className="space-y-2"><Label htmlFor="report">Report type</Label><select id="report" className="h-9 rounded-md border bg-background px-3 text-sm" value={selected} onChange={(event) => setSelected(Number(event.target.value))}>
        {academicReports.map((report, index) => <option value={index} key={report.url}>{report.label}</option>)}
      </select></div>
      {academicReports[selected].student && <div className="space-y-2"><Label htmlFor="report-student">Student record ID</Label><Input id="report-student" value={studentId} onChange={(event) => setStudentId(event.target.value)} type="number" min={1} required /></div>}
      <Button>Run report</Button>
    </form>}
    <ReportResult key={request.run} url={request.url} finance={finance} />
  </div>;
}

function ReportResult({ url, finance }: { url: string; finance: boolean }) {
  const [rows, setRows] = useState<RecordRow[]>([]);

  async function fetchData() {
    setRows([]);
    const response = await apiClient.get<RecordRow[] | RecordRow>(url);
    if (!Array.isArray(response) && typeof response.error === "string") { setRows([]); return []; }
    const data = Array.isArray(response) ? response : [response];
    setRows(data);
    return data;
  }

  return <>
    <ApiListPage title={finance ? "Finance reports" : "Academic reports"}
      description={finance ? "Review billed amounts, payments and outstanding balances." : "Review campus totals, student attendance and academic outcomes."} fetchData={fetchData} />
    <Button variant="outline" disabled={!rows.length} onClick={() => downloadCsv(finance ? "finance-summary" : "academic-report", rows)}><Download /> Export CSV</Button>
  </>;
}
