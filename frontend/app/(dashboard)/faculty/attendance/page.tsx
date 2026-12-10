"use client";

import { useEffect, useState, type FormEvent } from "react";
import { CalendarCheck, Search } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiClient } from "@/lib/api";
import { getCurrentFacultyRecord } from "@/lib/api/current-faculty";
import { unwrapBackendList } from "@/lib/api/pagination";
import { apiErrorMessage } from "@/lib/api/services/api";

const statuses = ["Present", "Absent", "Late", "Excused"] as const;
type Status = typeof statuses[number];
type Student = { id: number; name: string; roll_number: string; status: Status | null };
type Course = { id: number; name: string; course_code: string };

function dateInputValue() {
  const date = new Date();
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, "0"), String(date.getDate()).padStart(2, "0")].join("-");
}

export default function FacultyAttendancePage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [courseId, setCourseId] = useState("");
  const [day, setDay] = useState(dateInputValue);
  const [roster, setRoster] = useState<Student[]>([]);
  const [sheet, setSheet] = useState<{ course: number; day: string } | null>(null);
  const [changes, setChanges] = useState<Record<number, Status>>({});
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    void getCurrentFacultyRecord()
      .then((faculty) => apiClient.get("/courses/", { department: faculty.department, limit: 500 }))
      .then((data) => { if (active) setCourses(unwrapBackendList<Course>(data)); })
      .catch((error) => { if (active) setError(apiErrorMessage(error)); });
    return () => { active = false; };
  }, []);

  const visible = roster.filter((student) => `${student.name} ${student.roll_number}`.toLowerCase().includes(search.trim().toLowerCase()));
  const dirty = Object.keys(changes).length;

  async function load(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const studentRows = await apiClient.get<Student[]>(`/attendance/roster/${courseId}`, { day });
      setRoster(studentRows);
      setSheet({ course: Number(courseId), day });
      setChanges({});
    } catch (error) { setError(apiErrorMessage(error)); }
    finally { setBusy(false); }
  }

  async function save() {
    if (!sheet || !dirty) return;
    setBusy(true);
    setError("");
    try {
      const { saved } = await apiClient.put<{ saved: number }>("/attendance/batch", {
        course_id: sheet.course, date: sheet.day,
        records: Object.entries(changes).map(([student_id, status]) => ({ student_id: Number(student_id), status })),
      });
      setRoster((students) => students.map((student) => ({ ...student, status: changes[student.id] ?? student.status })));
      setChanges({});
      toast.success(`Saved attendance for ${saved} ${saved === 1 ? "student" : "students"}`);
    } catch (error) { setError(apiErrorMessage(error)); }
    finally { setBusy(false); }
  }

  return <>
    <PageHeader title="Class attendance" description="Load the enrolled roster and record attendance for a course and date." />
    {error && <p role="alert" className="mb-4 rounded-lg bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>}
    <form className="mb-5 flex flex-wrap items-end gap-4 rounded-xl border bg-card p-5" onSubmit={load}>
      <div className="min-w-56 flex-1 space-y-2">
        <Label htmlFor="course">Course</Label>
        <select className="h-9 w-full rounded-md border bg-background px-3 text-sm" id="course" value={courseId} onChange={(event) => setCourseId(event.target.value)} required disabled={busy || !!dirty}>
          <option value="">Choose a course</option>{courses.map((course) => <option key={course.id} value={course.id}>{course.course_code} · {course.name}</option>)}
        </select>
      </div>
      <div className="space-y-2"><Label htmlFor="day">Date</Label><Input id="day" type="date" value={day} onChange={(event) => setDay(event.target.value)} required disabled={busy || !!dirty} /></div>
      <Button type="submit" disabled={busy || !!dirty}>Load roster</Button>
    </form>

    {sheet && <section className="overflow-hidden rounded-xl border bg-card shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b p-4">
        <div className="relative w-full max-w-xs"><Search className="pointer-events-none absolute top-2.5 left-3 size-4 text-muted-foreground" /><Input type="search" className="pl-9" aria-label="Search roster" placeholder="Search roster" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
        <div className="flex flex-wrap gap-2"><Button variant="outline" onClick={() => setChanges((values) => ({ ...values, ...Object.fromEntries(visible.map((student) => [student.id, "Present"])) }))} disabled={busy || !visible.length}>Mark visible present</Button>
          <Button variant="ghost" onClick={() => setChanges({})} disabled={busy || !dirty}>Discard edits</Button>
          <Button onClick={() => void save()} disabled={busy || !dirty}><CalendarCheck /> {busy ? "Saving…" : dirty ? `Save ${dirty} changes` : "Save attendance"}</Button></div>
      </div>
      <Table>
        <TableHeader><TableRow className="bg-muted/50"><TableHead className="px-4">Student</TableHead><TableHead>Roll number</TableHead><TableHead>Attendance status</TableHead></TableRow></TableHeader>
        <TableBody>{visible.map((student) => <TableRow key={student.id}>
          <TableCell className="px-4 py-3 font-medium">{student.name}</TableCell><TableCell>{student.roll_number}</TableCell>
          <TableCell><select className="h-9 min-w-32 rounded-md border bg-background px-2 text-sm" disabled={busy} aria-label={`Attendance for ${student.name}`} value={changes[student.id] ?? student.status ?? ""} onChange={(event) => setChanges((values) => ({ ...values, [student.id]: event.target.value as Status }))}>
            <option value="" disabled>Unmarked</option>{statuses.map((status) => <option key={status} value={status}>{status}</option>)}
          </select></TableCell>
        </TableRow>)}</TableBody>
      </Table>
      {!visible.length && <p className="p-6 text-sm text-muted-foreground">{roster.length ? "No matching students." : "No students are enrolled in this course."}</p>}
    </section>}
  </>;
}
