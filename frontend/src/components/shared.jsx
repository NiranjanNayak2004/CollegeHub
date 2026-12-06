import React from "react";
import {
  Landmark,
  LayoutDashboard,
  LibraryBig,
  Files,
  ClipboardList,
  Megaphone,
  CalendarDays,
  CalendarClock,
  MessagesSquare,
  Users,
  Building2,
  UserRound,
  ArrowRight,
  Inbox,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
export const nav = [
  ["dashboard", "Overview", LayoutDashboard],
  ["classrooms", "Classrooms", LibraryBig],
  ["materials", "Study materials", Files],
  ["assignments", "Homework", ClipboardList],
  ["exams", "Examinations", CalendarClock],
  ["announcements", "Announcements", Megaphone],
  ["events", "Events & festivals", CalendarDays],
  ["doubts", "Doubt desk", MessagesSquare],
  ["users", "People", Users],
  ["departments", "Departments", Building2],
  ["profile", "My profile", UserRound],
];
export const titles = Object.fromEntries(nav.map(([key, name]) => [key, name]));
export function Brand() {
  return (
    <div className="brand">
      <i>
        <Landmark size={22} />
      </i>
      College<span>Hub</span>
    </div>
  );
}
export function Empty({ children = "Nothing here yet." }) {
  return (
    <div className="empty">
      <Inbox size={26} />
      <p>{children}</p>
    </div>
  );
}
export function Loading() {
  return (
    <div aria-label="Loading" role="status" className="skeleton">
      {[1, 2, 3].map((i) => (
        <i key={i} />
      ))}
    </div>
  );
}
export function CardHead({ title, to }) {
  return (
    <header className="cardhead">
      <h2>{title}</h2>
      {to && (
        <Link to={"/" + to}>
          View all <ArrowRight size={14} />
        </Link>
      )}
    </header>
  );
}
export function dateLabel(value, long = false) {
  return new Date(
    value?.length === 10 ? value + "T12:00:00" : value,
  ).toLocaleDateString("en-IN", {
    day: "numeric",
    month: long ? "long" : "short",
  });
}
export function Dialog({ title, close, children }) {
  const ref = React.useRef();
  React.useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <div className="dialoghead">
        <h2>{title}</h2>
        <button aria-label="Close" className="iconbtn" onClick={close}>
          <X size={19} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
