// Phase Board - Übersicht desktop widget
// Every 10 minutes: runs phases.py, which reads your PHASE_<N>.md / HANDOFF.md /
// PROGRESS.md files, and shows each project's phase and next step. No Claude.

import { run } from "uebersicht";

// ---------- settings you may change ----------
const PROJECT = "~/Shrinkhal-Github/phase-board-widget";
const MAX_ROWS = 40; // the card height decides how many are visible
// -------------------------------------------------

export const command =
  `mkdir -p ~/.phase-board; ` +
  `/usr/bin/python3 ${PROJECT}/backend/phases.py >/dev/null 2>~/.phase-board/error.log; ` +
  `cat ~/.phase-board/board.json`;

export const refreshFrequency = 10 * 60 * 1000; // 10 minutes

// Third card in the row, after Repo Radar and Contest Clock.
export const className = `
  /* Same grid as the macOS widgets (measured on a 1512 pt screen):
     card width = 20.3vw (one "medium" widget), gap = 1.02vw, left margin = 0.9vw.
     box-sizing: border-box -> width INCLUDES padding + border, like a native widget.
     All three cards share one height, so their tops and bottoms line up. */
  top: calc(36vh - 8px);
  left: calc(0.9vw + 2 * (max(20.3vw, 300px) + 1.02vw));
  box-sizing: border-box;
  width: max(20.3vw, 300px);
  height: 400px;
  padding: 14px 16px 12px;
  border-radius: 22px;
  background: rgba(13, 17, 23, 0.94);
  border: 1px solid #30363d;
  color: #e6edf3;
  font: 12px -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
  box-shadow: 0 8px 24px rgba(1, 4, 9, 0.6);

  .top { display: flex; align-items: center; gap: 10px; cursor: grab; }
  .top:active { cursor: grabbing; }
  .count { font-size: 40px; font-weight: 700; line-height: 1; color: #3fb950; }
  .title { font-weight: 600; font-size: 14px; color: #e6edf3; }
  .label { color: #7d8590; line-height: 1.35; }

  .list { margin-top: 10px; }
  .row { display: flex; gap: 8px; padding: 7px 0; border-top: 1px solid #21262d; cursor: pointer; }
  .row:hover .name { text-decoration: underline; }
  .phase { flex: none; width: 30px; height: 30px; border-radius: 8px; display: flex;
           align-items: center; justify-content: center; font-size: 12px; font-weight: 700;
           border: 1px solid #30363d; background: #161b22; color: #7d8590; }
  .phase.doing { color: #3fb950; border-color: rgba(46,160,67,0.4); background: rgba(46,160,67,0.15); }
  .phase.done  { color: #ffffff; background: #238636; border-color: rgba(240,246,252,0.1); }
  .info { flex: 1; overflow: hidden; }
  .line1 { display: flex; align-items: center; gap: 6px; }
  .name { font-weight: 600; color: #4493f8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .focus { flex: none; font-size: 10px; padding: 0 6px; line-height: 16px; border-radius: 2em;
           color: #d29922; border: 1px solid rgba(210,153,34,0.4); background: rgba(210,153,34,0.12); }
  .ago { flex: none; margin-left: auto; color: #7d8590; font-size: 10px; }
  .next { color: #7d8590; font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .next b { color: #e6edf3; font-weight: 500; }

  .foot { margin-top: 8px; padding-top: 8px; border-top: 1px solid #21262d; color: #7d8590; font-size: 10px; }
  [data-board-root] { height: 100%; display: flex; flex-direction: column; }
  /* The list scrolls (trackpad / mouse wheel). The bottom fades only while
     there is more below, so the last row is clear once you reach it. */
  .list { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden;
          overscroll-behavior: contain; scrollbar-width: thin; }
  .list::-webkit-scrollbar { width: 6px; }
  .list::-webkit-scrollbar-track { background: transparent; }
  .list::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }
  .list::-webkit-scrollbar-thumb:hover { background: #484f58; }
  .list.more { -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 18px), transparent); }
  .foot { margin-top: auto; }
  .grip { position: absolute; right: 7px; bottom: 7px; width: 12px; height: 12px;
          cursor: nwse-resize; opacity: 0.4;
          border-right: 2px solid #7d8590; border-bottom: 2px solid #7d8590; border-radius: 0 0 4px 0; }
  .grip:hover { opacity: 1; }
  .logo { width: 18px; height: 18px; border-radius: 5px; vertical-align: -3px; margin-right: 6px; }
`;

// ---------- helpers ----------

function ago(unixSeconds) {
  if (!unixSeconds) return "";
  const seconds = Date.now() / 1000 - unixSeconds;
  const days = Math.floor(seconds / 86400);
  if (days >= 1) return days + "d ago";
  const hours = Math.floor(seconds / 3600);
  return hours >= 1 ? hours + "h ago" : "now";
}

function quote(path) {
  return '"' + path.replace(/(["\\$`])/g, "\\$1") + '"';
}

// Click a project -> open its phase doc / HANDOFF; no doc -> Terminal in the folder
function openProject(project) {
  if (project.source) {
    run("open " + quote(project.source));
  } else {
    run("open -a Terminal " + quote(project.path));
  }
}

// ---------- dragging (same as the other two cards, own saved spot) ----------

const POSITION_KEY = "phase-board-position";
const SIZE_KEY = POSITION_KEY + "-size";

function loadPosition() {
  try {
    return JSON.parse(localStorage.getItem(POSITION_KEY));
  } catch (e) {
    return null;
  }
}

function savePosition(left, top) {
  try {
    localStorage.setItem(POSITION_KEY, JSON.stringify({ left: left, top: top }));
  } catch (e) {}
}

function widgetBox(element) {
  const root = element.closest("[data-board-root]");
  return root ? root.parentElement : null;
}

function loadSize() {
  try {
    return JSON.parse(localStorage.getItem(SIZE_KEY));
  } catch (e) {
    return null;
  }
}

// Runs every time the card is drawn: put it back at its saved spot and size
function placeAtSavedSpot(rootElement) {
  if (!rootElement) return;
  const box = rootElement.parentElement;
  if (!box) return;
  const saved = loadPosition();
  if (saved) {
    box.style.left = saved.left + "px";
    box.style.top = saved.top + "px";
  }
  const size = loadSize();
  if (size) {
    box.style.width = size.width + "px";
    box.style.height = size.height + "px";
  }
}

// The card you move or resize comes to the front (newer touch = higher layer)
function bringToFront(box) {
  box.style.zIndex = String(Math.floor(Date.now() / 1000) % 1000000);
}

function startDrag(event) {
  const box = widgetBox(event.currentTarget);
  if (!box) return;
  event.preventDefault();
  bringToFront(box);
  const start = box.getBoundingClientRect();
  const mouseX = event.clientX;
  const mouseY = event.clientY;

  function move(e) {
    box.style.left = start.left + (e.clientX - mouseX) + "px";
    box.style.top = start.top + (e.clientY - mouseY) + "px";
  }

  function drop() {
    window.removeEventListener("mousemove", move);
    window.removeEventListener("mouseup", drop);
    const end = box.getBoundingClientRect();
    savePosition(Math.round(end.left), Math.round(end.top));
  }

  window.addEventListener("mousemove", move);
  window.addEventListener("mouseup", drop);
}

function resetPosition(event) {
  try {
    localStorage.removeItem(POSITION_KEY);
    localStorage.removeItem(SIZE_KEY);
  } catch (e) {}
  const box = widgetBox(event.currentTarget);
  if (box) {
    box.style.left = "";
    box.style.top = "";
    box.style.width = "";
    box.style.height = "";
  }
}

// ---------- scrolling ----------
// Adds the bottom fade only when there are more rows below what you can see.
function updateFade(list) {
  if (!list) return;
  const more = list.scrollTop + list.clientHeight < list.scrollHeight - 2;
  list.classList.toggle("more", more);
}

// ---------- resizing: drag the grip in the bottom-right corner ----------
// A bigger card just shows more rows (the list fills whatever height it gets).

const MIN_WIDTH = 240;
const MIN_HEIGHT = 180;

function startResize(event) {
  const box = widgetBox(event.currentTarget);
  if (!box) return;
  event.preventDefault();
  event.stopPropagation();          // don't also start a drag-to-move
  bringToFront(box);

  const start = box.getBoundingClientRect();
  const mouseX = event.clientX;
  const mouseY = event.clientY;

  function move(e) {
    const width = Math.max(MIN_WIDTH, start.width + (e.clientX - mouseX));
    const height = Math.max(MIN_HEIGHT, start.height + (e.clientY - mouseY));
    box.style.width = width + "px";
    box.style.height = height + "px";
    updateFade(box.querySelector(".list"));
  }

  function drop() {
    window.removeEventListener("mousemove", move);
    window.removeEventListener("mouseup", drop);
    const end = box.getBoundingClientRect();
    try {
      localStorage.setItem(SIZE_KEY, JSON.stringify({ width: Math.round(end.width), height: Math.round(end.height) }));
    } catch (e) {}
  }

  window.addEventListener("mousemove", move);
  window.addEventListener("mouseup", drop);
}

// ---------- what gets drawn ----------

export const render = ({ output }) => {
  let board = null;
  try {
    board = JSON.parse(output);
  } catch (e) {
    return (
      <div data-board-root ref={placeAtSavedSpot}>
        <div className="top" onMouseDown={startDrag} onDoubleClick={resetPosition}>
          <div className="title"><img className="logo" src="phase-board.widget/icon.png" alt="" onError={(e) => (e.currentTarget.style.display = "none")} />Phase Board</div>
        </div>
        <div className="foot">Waiting for the first scan… (errors go to ~/.phase-board/error.log)</div>
      </div>
    );
  }

  const projects = board.projects;
  const doing = projects.filter((p) => p.status === "doing").length;

  return (
    <div data-board-root ref={placeAtSavedSpot}>
      <div className="grip" onMouseDown={startResize} title="Drag to resize" />
      <div className="top" onMouseDown={startDrag} onDoubleClick={resetPosition}
           title="Drag to move · double-click to reset">
        <div className="count">{doing}</div>
        <div className="label">
          <div className="title"><img className="logo" src="phase-board.widget/icon.png" alt="" onError={(e) => (e.currentTarget.style.display = "none")} />Phase Board</div>
          phases in progress · {projects.length} projects
        </div>
      </div>

      <div className="list" ref={updateFade} onScroll={(e) => updateFade(e.currentTarget)}>
        {projects.slice(0, MAX_ROWS).map((p) => (
          <div className="row" key={p.path} onClick={() => openProject(p)} title={p.rel}>
            <div className={"phase " + p.status}>{p.phase === null ? "–" : "P" + p.phase}</div>
            <div className="info">
              <div className="line1">
                <span className="name">{p.name}</span>
                {p.focus && <span className="focus">{p.focus}</span>}
                <span className="ago">{ago(p.last_commit)}</span>
              </div>
              <div className="next"><b>next:</b> {p.next || p.title || "—"}</div>
            </div>
          </div>
        ))}
      </div>

      <div className="foot">
        updated {new Date(board.generated_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        {"  ·  click to open"}
      </div>
    </div>
  );
};
