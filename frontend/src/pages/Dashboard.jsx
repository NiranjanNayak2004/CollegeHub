import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  CalendarDays,
  BookOpen,
  ClipboardList,
  Files,
  GraduationCap,
  Users,
  Building2,
  MessagesSquare,
  Megaphone,
  ArrowRight,
  CalendarClock,
  LibraryBig,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
  CartesianGrid,
  Tooltip,
} from "recharts";
import { api, message } from "../services/api";
import { CardHead, Empty, Loading, dateLabel } from "../components/shared";
const tiles = {
  student: [
    ["classrooms", "Enrolled classes", LibraryBig, "classrooms"],
    ["materials", "Study materials", Files, "materials"],
    ["active_homework", "Active homework", ClipboardList, "assignments"],
    ["upcoming_exams", "Upcoming exams", GraduationCap, "exams"],
  ],
  teacher: [
    ["classrooms", "Assigned classes", LibraryBig, "classrooms"],
    ["materials", "Uploaded materials", Files, "materials"],
    ["active_homework", "Active homework", ClipboardList, "assignments"],
    ["open_doubts", "Open doubts", MessagesSquare, "doubts"],
  ],
  principal: [
    ["students", "Students", GraduationCap, "users"],
    ["teachers", "Teachers", Users, "users"],
    ["departments", "Departments", Building2, "departments"],
    ["classrooms", "Classrooms", LibraryBig, "classrooms"],
  ],
  hod: [
    ["students", "Department students", GraduationCap, "users"],
    ["teachers", "Department teachers", Users, "users"],
    ["classrooms", "Classrooms", LibraryBig, "classrooms"],
    ["upcoming_exams", "Upcoming exams", CalendarClock, "exams"],
  ],
};
const types = {
  assignments: ["Homework", "mint"],
  exams: ["Exam", "peach"],
  events: ["Event", "violet"],
};
export default function Dashboard({ user }) {
  const [data, set] = useState(null),
    [error, fail] = useState("");
  useEffect(() => {
    api
      .get("/dashboard")
      .then((r) => set(r.data))
      .catch((e) => fail(message(e)));
  }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <Loading />;
  const { stats, agenda, activity, announcements, materials } = data;
  const today = new Date();
  const first = user.name.split(" ")[0];
  const student = user.role === "student";
  const summary = {
    student: "Your classes, deadlines and campus updates in one place.",
    teacher:
      "Your teaching schedule, classroom resources and student questions.",
    hod: "A department view of people, classrooms and upcoming examinations.",
    principal:
      "An institution-wide view of people, academic activity and campus life.",
  }[user.role];
  const calendar = (
    <section className="card">
      <CardHead title="Coming up" />
      {agenda.length ? (
        agenda.slice(0, 4).map((r) => (
          <Link
            className="agenda rowlink"
            key={r.kind + r.id}
            to={"/" + r.kind + "?open=" + r.id}
          >
            <div className="datebox">
              <small>
                {new Date(r.when + "T12:00").toLocaleDateString("en", {
                  month: "short",
                })}
              </small>
              <strong>{r.when.slice(-2)}</strong>
            </div>
            <div className="rowbody">
              <strong>{r.title}</strong>
              <small>{r.classroom || r.location}</small>
            </div>
            <span className={"pill " + types[r.kind][1]}>
              {types[r.kind][0]}
            </span>
          </Link>
        ))
      ) : (
        <Empty>No upcoming deadlines or events.</Empty>
      )}
    </section>
  );
  const notices = (
    <section className="card">
      <CardHead title="Noticeboard" to="announcements" />
      {announcements.length ? (
        announcements.map((a) => (
          <Link
            key={a.id}
            className="notice rowlink"
            to={"/announcements?open=" + a.id}
          >
            <div className="noticeicon">
              <Megaphone size={17} />
            </div>
            <div className="rowbody">
              <small>
                {a.classroom || a.department || "Institution-wide"} ·{" "}
                {dateLabel(a.created_at)}
              </small>
              <strong>{a.title}</strong>
            </div>
          </Link>
        ))
      ) : (
        <Empty>No announcements yet.</Empty>
      )}
    </section>
  );
  const resources = (
    <section className="card">
      <CardHead title="Latest materials" to="materials" />
      {materials.length ? (
        materials.map((r) => (
          <Link
            className="notice rowlink"
            key={r.id}
            to={"/materials?open=" + r.id}
          >
            <i className="statIcon blue">
              <Files size={18} />
            </i>
            <div className="rowbody">
              <strong>{r.title}</strong>
              <small>
                {r.subject} · {r.original_name.split(".").pop().toUpperCase()}
              </small>
            </div>
            <ArrowUpRight size={16} />
          </Link>
        ))
      ) : (
        <Empty>No materials yet.</Empty>
      )}
    </section>
  );
  const chart = (
    <section className="card">
      <CardHead title="Classroom activity" />
      <div className="chartlegend">
        <i /> Materials <i /> Homework
      </div>
      {activity.length ? (
        <ResponsiveContainer width="100%" height={175}>
          <BarChart
            data={activity}
            margin={{ left: -20, right: 12, top: 8, bottom: 4 }}
          >
            <CartesianGrid vertical={false} strokeDasharray="3 4" />
            <XAxis
              dataKey="name"
              tickFormatter={(s) =>
                s
                  .split(" ")
                  .map((w) => w[0])
                  .join("")
              }
              tickLine={false}
              axisLine={false}
              fontSize={11}
            />
            <YAxis
              allowDecimals={false}
              tickLine={false}
              axisLine={false}
              fontSize={10}
            />
            <Tooltip />
            <Bar
              isAnimationActive={false}
              dataKey="Materials"
              fill="#6962cc"
              radius={[4, 4, 0, 0]}
            />
            <Bar
              isAnimationActive={false}
              dataKey="Homework"
              fill="#b3dacf"
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      ) : (
        <Empty />
      )}
    </section>
  );
  return (
    <>
      <div className="hero">
        <div>
          <div className="herodate">
            <CalendarDays size={14} />
            {today.toLocaleDateString("en-IN", {
              weekday: "long",
              day: "numeric",
              month: "long",
              year: "numeric",
            })}
          </div>
          <h1>
            Welcome back, <em>{first}.</em>
          </h1>
          <p>{summary}</p>
          <Link to="/classrooms">
            Explore classrooms <ArrowRight size={14} />
          </Link>
        </div>
        <img src="/campus.png" alt="" className="campus" />
      </div>
      <div className="sectiontitle">
        <h2>
          {student
            ? "Academic overview"
            : user.role === "principal"
              ? "Institution overview"
              : user.role === "hod"
                ? "Department overview"
                : "Teaching overview"}
        </h2>
      </div>
      <div className="metrics">
        {tiles[user.role].map(([key, label, Icon, path], i) => (
          <Link to={"/" + path} className="metric" key={key}>
            <div>
              <i
                className={"statIcon " + ["violet", "blue", "mint", "peach"][i]}
              >
                <Icon size={19} />
              </i>
              <ArrowUpRight size={15} />
            </div>
            <b>{stats[key]}</b>
            <span>{label}</span>
          </Link>
        ))}
      </div>
      <div className="dashboardgrid">
        <div>
          {student || user.role === "hod" ? calendar : chart}
          {student ? resources : user.role === "hod" ? chart : calendar}
        </div>
        <div>
          {notices}
          {student ? chart : resources}
        </div>
      </div>
    </>
  );
}
