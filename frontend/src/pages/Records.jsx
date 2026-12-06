import React, { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import {
  Search,
  Plus,
  ChevronRight,
  Download,
  Pencil,
  Trash2,
  LockKeyhole,
  Check,
} from "lucide-react";
import { api, all, message } from "../services/api";
import {
  titles,
  nav,
  Empty,
  Dialog,
  Loading,
  dateLabel,
} from "../components/shared";
const permissions = {
  departments: ["principal"],
  users: ["principal", "hod"],
  classrooms: ["principal", "hod"],
  materials: ["teacher"],
  assignments: ["teacher"],
  exams: ["hod", "principal"],
  events: ["hod", "principal"],
  announcements: ["principal", "hod", "teacher"],
  doubts: ["student"],
};
const singular = {
  departments: "department",
  users: "account",
  classrooms: "classroom",
  materials: "material",
  assignments: "assignment",
  announcements: "announcement",
  events: "event",
  exams: "examination",
  doubts: "doubt",
};
const fields = {
  departments: ["name"],
  users: ["name", "email", "role", "department_id", "password", "active"],
  classrooms: [
    "name",
    "department_id",
    "academic_year",
    "semester",
    "section",
    "teachers",
    "students",
  ],
  materials: ["title", "subject", "classroom_id", "description", "file"],
  assignments: ["title", "subject", "classroom_id", "due_date", "description"],
  announcements: ["title", "classroom_id", "priority", "description"],
  events: ["title", "location", "start_date", "end_date", "description"],
  exams: [
    "title",
    "classroom_id",
    "date",
    "start_time",
    "end_time",
    "room",
    "description",
  ],
  doubts: ["title", "classroom_id", "teacher_id", "private", "description"],
};
const label = (k) =>
  ({
    private: "Private · only you and the selected teacher",
    active: "Account active",
    teacher_id: "Assigned teacher",
    department_id: "Department",
    classroom_id: "Classroom",
    file: "Document (PDF, DOCX or PPTX)",
    teachers: "Assigned teachers",
    students: "Enrolled students",
  })[k] || k.replaceAll("_", " ");
const today = () => new Date().toLocaleDateString("en-CA");
function status(r, kind) {
  if (kind === "users") return r.active ? "Active" : "Inactive";
  if (kind === "assignments")
    return r.due_date < today() ? "Overdue" : "Pending";
  if (kind === "events") return r.end_date < today() ? "Past" : "Upcoming";
  if (kind === "exams") return r.date < today() ? "Past" : "Upcoming";
  return r.status || r.priority || "";
}
function describe(r, k) {
  return {
    departments: "Academic department",
    users: r.email,
    classrooms: [
      r.department,
      "Semester " + r.semester,
      "Section " + r.section,
    ].join(" · "),
    materials:
      r.subject + " · " + r.original_name?.split(".").pop().toUpperCase(),
    assignments: r.subject + " · Due " + dateLabel(r.due_date || "2000-01-01"),
    announcements: r.classroom || r.department || "Institution-wide",
    events: r.location + " · " + dateLabel(r.start_date || "2000-01-01"),
    exams: r.room + " · " + dateLabel(r.date || "2000-01-01"),
    doubts: (r.private ? "Private" : "Public") + " · " + r.classroom,
  }[k];
}
function Form({ kind, row, user, close, saved }) {
  const edit = !!row;
  const [v, set] = useState({
    ...{
      active: true,
      private: false,
      priority: "Normal",
      role: user.role === "hod" ? "teacher" : "student",
    },
    ...row,
    teachers: (row?.teachers || []).map((x) => String(x.id)),
    students: (row?.students || []).map((x) => String(x.id)),
  });
  const [refs, load] = useState({}),
    [assigned, assign] = useState([]),
    [err, fail] = useState(""),
    [busy, wait] = useState(false);
  const setField = (k, value) =>
    set((old) => ({
      ...old,
      [k]: value,
      ...(k === "classroom_id" ? { teacher_id: "" } : {}),
      ...(k === "department_id" ? { teachers: [], students: [] } : {}),
    }));
  useEffect(() => {
    let live = true;
    async function run() {
      const obj = {};
      if (fields[kind].includes("department_id"))
        obj.departments = await all("/departments");
      if (kind === "classrooms") obj.people = await all("/users");
      if (
        fields[kind].includes("classroom_id") &&
        (kind !== "announcements" || user.role === "teacher")
      )
        obj.classes = await all("/classrooms");
      if (live) load(obj);
    }
    run().catch((e) => fail(message(e)));
    return () => {
      live = false;
    };
  }, [kind, user.role]);
  useEffect(() => {
    let live = true;
    assign([]);
    if (kind === "doubts" && v.classroom_id)
      api
        .get("/classrooms/" + v.classroom_id)
        .then((r) => live && assign(r.data.teachers))
        .catch((e) => fail(message(e)));
    return () => {
      live = false;
    };
  }, [kind, v.classroom_id]);
  async function submit(e) {
    e.preventDefault();
    fail("");
    wait(true);
    try {
      let data = v;
      if (kind === "materials" && !edit) {
        data = new FormData();
        fields.materials.forEach((k) => data.append(k, v[k] || ""));
      }
      await api.request({
        url: "/" + kind + (edit ? "/" + row.id : ""),
        method: edit ? "put" : "post",
        data,
      });
      saved();
    } catch (e) {
      fail(message(e));
    } finally {
      wait(false);
    }
  }
  return (
    <Dialog title={(edit ? "Edit " : "New ") + singular[kind]} close={close}>
      <form onSubmit={submit} className="form">
        {fields[kind]
          .filter(
            (k) =>
              !(
                kind === "announcements" &&
                k === "classroom_id" &&
                user.role !== "teacher"
              ) &&
              !(
                edit &&
                ["department_id", "classroom_id", "role", "file"].includes(k)
              ),
          )
          .map((k) => {
            let opts = {
              department_id: refs.departments,
              classroom_id: refs.classes,
              teacher_id: assigned,
              role: (user.role === "hod"
                ? ["teacher"]
                : ["hod", "teacher", "student"]
              ).map((x) => ({ id: x, name: x })),
              priority: ["Normal", "Important", "Urgent"].map((x) => ({
                id: x,
                name: x,
              })),
            }[k];
            if (["teachers", "students"].includes(k)) {
              const pool = (refs.people || []).filter(
                (x) =>
                  x.active &&
                  String(x.department_id) === String(v.department_id) &&
                  x.role === (k === "teachers" ? "teacher" : "student"),
              );
              return (
                <fieldset key={k}>
                  <legend>{label(k)}</legend>
                  {pool.length ? (
                    pool.map((p) => (
                      <label className="check" key={p.id}>
                        <input
                          type="checkbox"
                          checked={v[k].includes(String(p.id))}
                          onChange={(e) =>
                            setField(
                              k,
                              e.target.checked
                                ? [...v[k], String(p.id)]
                                : v[k].filter((i) => i !== String(p.id)),
                            )
                          }
                        />
                        {p.name}
                      </label>
                    ))
                  ) : (
                    <small>Select a department with active members.</small>
                  )}
                </fieldset>
              );
            }
            if (k === "private" || k === "active")
              return (
                <label className="check" key={k}>
                  <input
                    type="checkbox"
                    checked={v[k]}
                    onChange={(e) => setField(k, e.target.checked)}
                  />
                  {label(k)}
                </label>
              );
            return (
              <label key={k}>
                {kind === "exams" && k === "title"
                  ? "Subject"
                  : kind === "exams" && k === "description"
                    ? "Instructions"
                    : label(k)}
                {[
                  "department_id",
                  "classroom_id",
                  "teacher_id",
                  "role",
                  "priority",
                ].includes(k) ? (
                  <select
                    aria-label={label(k)}
                    required
                    value={v[k] || ""}
                    onChange={(e) => setField(k, e.target.value)}
                  >
                    <option value="">Select an option</option>
                    {(opts || []).map((x) => (
                      <option key={x.id} value={x.id}>
                        {x.name}
                      </option>
                    ))}
                  </select>
                ) : k === "description" ? (
                  <textarea
                    rows="3"
                    value={v[k] || ""}
                    onChange={(e) => setField(k, e.target.value)}
                  />
                ) : k === "file" ? (
                  <input
                    required
                    type="file"
                    accept=".pdf,.pptx,.docx"
                    onChange={(e) => setField(k, e.target.files[0])}
                  />
                ) : (
                  <input
                    required={!(edit && k === "password")}
                    minLength={k === "password" ? 10 : undefined}
                    type={
                      k.includes("time")
                        ? "time"
                        : k.includes("date")
                          ? "date"
                          : k === "semester"
                            ? "number"
                            : ["email", "password"].includes(k)
                              ? k
                              : "text"
                    }
                    value={v[k] || ""}
                    onChange={(e) => setField(k, e.target.value)}
                    placeholder={
                      edit && k === "password"
                        ? "Leave blank to keep current password"
                        : undefined
                    }
                  />
                )}
              </label>
            );
          })}
        {err && <p role="alert">{err}</p>}
        <div className="actions">
          <button type="button" className="secondary" onClick={close}>
            Cancel
          </button>
          <button className="primary" disabled={busy}>
            {busy ? "Saving…" : "Save " + singular[kind]}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
export default function Records({ kind, user, toast }) {
  const [rows, set] = useState(null),
    [error, fail] = useState(""),
    [search, query] = useState(""),
    [detail, show] = useState(null),
    [form, edit] = useState(null),
    [confirm, ask] = useState(false),
    [reply, answer] = useState(""),
    [busy, wait] = useState(false),
    [version, refresh] = useState(0),
    [filter, pick] = useState("All");
  const [params, setParams] = useSearchParams(),
    id = params.get("open"),
    classId = params.get("classroom");
  const Icon = nav.find((n) => n[0] === kind)[2];
  useEffect(() => {
    let live = true;
    set(null);
    fail("");
    all(
      "/" +
        kind +
        (classId ? "?classroom_id=" + encodeURIComponent(classId) : ""),
    )
      .then((r) => live && set(r))
      .catch((e) => live && fail(message(e)));
    return () => {
      live = false;
    };
  }, [kind, version, classId]);
  useEffect(() => {
    let live = true;
    show(null);
    answer("");
    if (id)
      api
        .get("/" + kind + "/" + id)
        .then((r) => live && show(r.data))
        .catch((e) => live && fail(message(e)));
    return () => {
      live = false;
    };
  }, [id, kind, version]);
  function open(key) {
    const next = new URLSearchParams(params);
    key ? next.set("open", key) : next.delete("open");
    setParams(next);
  }
  function done(note) {
    edit(null);
    ask(false);
    open(null);
    refresh((x) => x + 1);
    toast(note);
  }
  async function action(fn, note) {
    wait(true);
    try {
      await fn();
      done(note);
    } catch (e) {
      toast(message(e));
    } finally {
      wait(false);
    }
  }
  async function download() {
    try {
      const r = await api.get("/materials/" + detail.id + "/download", {
        responseType: "blob",
      });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(r.data);
      a.download = detail.original_name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    } catch (e) {
      toast(message(e));
    }
  }
  const allowed = permissions[kind].includes(user.role);
  const editable =
    detail &&
    allowed &&
    kind !== "doubts" &&
    (kind === "users"
      ? detail.role !== "principal" &&
        (user.role === "principal" || detail.role === "teacher")
      : !detail.author_id || kind === "exams" || detail.author_id === user.id);
  const deletable =
    editable &&
    ["materials", "assignments", "events", "exams", "announcements"].includes(
      kind,
    );
  const options = [
    ...new Set((rows || []).map((r) => status(r, kind)).filter(Boolean)),
  ];
  const list = (rows || []).filter(
    (r) =>
      (filter === "All" || status(r, kind) === filter) &&
      (r.name || r.title).toLowerCase().includes(search.toLowerCase()),
  );
  return (
    <>
      <div className="pagehead">
        <div>
          <h1>{titles[kind]}</h1>
          <p>
            {
              {
                classrooms:
                  "Class spaces, teaching staff and enrolled students.",
                materials: "Lecture notes and resources from your classrooms.",
                assignments: "Classwork and upcoming submission dates.",
                announcements:
                  "The latest notices from your academic community.",
                events: "Festivals, programmes and gatherings on campus.",
                exams: "Examination dates, rooms and instructions.",
                doubts: "Questions and answers from your classrooms.",
                users: "Manage accounts and department access.",
                departments: "Academic departments across the institution.",
              }[kind]
            }
          </p>
        </div>
        {allowed && (
          <button className="primary" onClick={() => edit({})}>
            <Plus size={16} /> New {singular[kind]}
          </button>
        )}
      </div>
      <section className="card records">
        <div className="toolbar">
          <label className="search">
            <Search size={16} />
            <input
              aria-label="Search records"
              placeholder={"Search " + titles[kind].toLowerCase()}
              value={search}
              onChange={(e) => query(e.target.value)}
            />
          </label>
          {options.length > 0 && (
            <select
              aria-label="Filter by status"
              value={filter}
              onChange={(e) => pick(e.target.value)}
            >
              <option value="All">All statuses</option>
              {options.map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          )}
        </div>
        {error ? (
          <p role="alert">{error}</p>
        ) : !rows ? (
          <Loading />
        ) : !list.length ? (
          <Empty>
            {search ? "No matching records." : "No records to display."}
          </Empty>
        ) : (
          list.map((r, i) => (
            <button
              className="record rowlink"
              key={r.id}
              onClick={() => open(r.id)}
            >
              <i
                className={
                  "statIcon " + ["violet", "mint", "blue", "peach"][i % 4]
                }
              >
                <Icon size={20} />
              </i>
              <div className="rowbody">
                <strong>{r.name || r.title}</strong>
                <small>{describe(r, kind)}</small>
              </div>
              {status(r, kind) && (
                <span className="pill violet">{status(r, kind)}</span>
              )}
              <ChevronRight size={16} />
            </button>
          ))
        )}
      </section>
      {detail && !form && !confirm && (
        <Dialog title={detail.name || detail.title} close={() => open(null)}>
          <div className="detail">
            <p className="muted">{describe(detail, kind)}</p>
            {detail.description && <p>{detail.description}</p>}
            <dl>
              {[
                "author",
                "role",
                "academic_year",
                "start_date",
                "end_date",
                "start_time",
                "end_time",
                "priority",
                "status",
                "teacher_id",
              ]
                .filter((k) => detail[k] && k !== "teacher_id")
                .map((k) => (
                  <React.Fragment key={k}>
                    <dt>{label(k)}</dt>
                    <dd>{detail[k]}</dd>
                  </React.Fragment>
                ))}
            </dl>
            {kind === "classrooms" && (
              <>
                {["teachers", "students"].map((k) => (
                  <div key={k}>
                    <h3>{label(k)}</h3>
                    <p>
                      {detail[k].map((u) => u.name).join(", ") ||
                        "None assigned"}
                    </p>
                  </div>
                ))}
                <div className="actions">
                  <Link
                    className="secondary"
                    to={"/materials?classroom=" + detail.id}
                  >
                    Study materials
                  </Link>
                  <Link
                    className="secondary"
                    to={"/assignments?classroom=" + detail.id}
                  >
                    Homework
                  </Link>
                </div>
              </>
            )}
            {kind === "materials" && (
              <button className="primary" onClick={download}>
                <Download size={16} /> Download document
              </button>
            )}
            {kind === "doubts" && (
              <>
                <h3>
                  {detail.private ? (
                    <>
                      <LockKeyhole size={15} /> Private replies
                    </>
                  ) : (
                    "Classroom replies"
                  )}
                </h3>
                {detail.replies.map((r) => (
                  <blockquote key={r.id}>
                    <b>{r.author}</b>
                    <p>{r.body}</p>
                  </blockquote>
                ))}
                {!detail.replies.length && (
                  <p className="muted">Awaiting a response.</p>
                )}
                {detail.status !== "Resolved" && user.role === "teacher" && (
                  <form
                    className="form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      action(
                        () =>
                          api.post("/doubts/" + id + "/replies", {
                            body: reply,
                          }),
                        "Reply posted.",
                      );
                    }}
                  >
                    <label>
                      Your response
                      <textarea
                        required
                        value={reply}
                        onChange={(e) => answer(e.target.value)}
                      />
                    </label>
                    <button className="primary" disabled={busy}>
                      Post response
                    </button>
                  </form>
                )}
                {detail.status !== "Resolved" &&
                  detail.author_id === user.id && (
                    <button
                      className="secondary"
                      disabled={busy}
                      onClick={() =>
                        action(
                          () => api.post("/doubts/" + id + "/resolve"),
                          "Doubt resolved.",
                        )
                      }
                    >
                      <Check size={15} /> Mark resolved
                    </button>
                  )}
              </>
            )}
            {editable && (
              <div className="actions">
                <button className="secondary" onClick={() => edit(detail)}>
                  <Pencil size={15} /> Edit
                </button>
                {deletable && (
                  <button
                    className="secondary danger"
                    onClick={() => ask(true)}
                  >
                    <Trash2 size={15} /> Delete
                  </button>
                )}
              </div>
            )}
          </div>
        </Dialog>
      )}
      {form && (
        <Form
          kind={kind}
          row={form.id ? form : null}
          user={user}
          close={() => edit(null)}
          saved={() => done("Changes saved.")}
        />
      )}
      {confirm && (
        <Dialog
          title={"Delete " + singular[kind] + "?"}
          close={() => ask(false)}
        >
          <div className="detail">
            <p>“{detail?.title}” will be permanently removed.</p>
            <div className="actions">
              <button className="secondary" onClick={() => ask(false)}>
                Cancel
              </button>
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  action(
                    () => api.delete("/" + kind + "/" + id),
                    "Record deleted.",
                  )
                }
              >
                Delete
              </button>
            </div>
          </div>
        </Dialog>
      )}
    </>
  );
}
