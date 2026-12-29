import React, { createContext, useContext, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ConfigProvider, Modal, Input, Radio, Button } from "antd";
import { JSONUIProvider, Renderer, defineRegistry } from "@json-render/react";
import {
  Star,
  Search,
  Plus,
  LayoutGrid,
  List,
  BookOpen,
  MessagesSquare,
  RotateCcw,
  LibraryBig,
  Aperture,
  Box,
  Map as MapIcon,
  Type,
  AudioLines,
  NotebookPen,
  ArrowUpRight,
  GraduationCap,
} from "lucide-react";
import {
  draftSchema,
  makeCatalog,
  scopes,
  type Draft,
  type Library,
  type ProtoProject,
} from "./catalog.mts";
import { openProtoCollection } from "./repository.mts";
import "./workspace.css";

declare const PROTO_PROJECT: ProtoProject;
const source = PROTO_PROJECT;
const scenario =
  ["timeout", "denied"].find((k) => location.hash === "#" + k) ?? "normal";
const repo = openProtoCollection(source, scenario);
const defaultDraft: Draft = {
  name: "",
  description: "",
  kind: "文档",
  scope: "个人",
};
const limit = source.actions.nameLimit;
const validator = draftSchema(limit);
const hasDetail = source.project.template === "library";
const categories = ["全部", ...scopes, "我的收藏"];
const artwork = [Box, Aperture, MapIcon, Type, AudioLines, NotebookPen];
const positions = new Map(source.fixtures.map((row,i) => [row.id,i]));
const unit = (row:Library) => row.kind === "文档" ? "个文档" : "条问答";
const choices = [
  {field:"kind", label:"知识库类型", options:["文档","问答"]},
  {field:"scope", label:"所属分区", options:scopes},
] as const;
function useProtoWorkspace() {
  const [rows, replaceRows] = useState(repo.list);
  const [filter, select] = useState(categories[0]);
  const [query, search] = useState("");
  const [list, setList] = useState(false);
  const [detail, inspect] = useState("");
  const [open, show] = useState(false);
  const [draft, edit] = useState(defaultDraft);
  const [error, warn] = useState("");
  const [busy, pending] = useState(false);
  const submitting = useRef(false);
  const reset = () => {
    select(categories[0]);
    search("");
  };
  const counts = React.useMemo(() => {
    const totals = new Map<string,number>([["全部",rows.length]]);
    const add = (key:string) => totals.set(key,(totals.get(key) ?? 0)+1);
    for (const row of rows) {
      add(row.scope);
      if (row.starred) add("我的收藏");
    }
    return totals;
  },[rows]);
  const results = React.useMemo(() => {
    const term = query.trim().toLowerCase();
    return rows.filter(row => {
      if (filter === "我的收藏" ? !row.starred : filter !== "全部" && row.scope !== filter) return false;
      return !term || row.name.toLowerCase().includes(term) || row.description.toLowerCase().includes(term);
    });
  },[rows,filter,query]);
  const handlers = {
    "studio.openCreate": async () => {
      edit({
        ...defaultDraft,
        scope: scopes.find((s) => s === filter) ?? "个人",
      });
      warn("");
      show(true);
    },
    "library.create": async () => {
      if (!open || submitting.current) return;
      const fields = validator.safeParse(draft);
      if (!fields.success) {
        warn(!draft.name.trim() ? "请输入知识库名称" : "请检查名称或描述长度");
        return;
      }
      submitting.current = true;
      pending(true);
      warn("");
      try {
        await repo.create(fields.data);
        replaceRows(repo.list());
        reset();
        show(false);
      } catch (e) {
        warn(e instanceof Error ? e.message : "保存失败，请重试");
      } finally {
        submitting.current = false;
        pending(false);
      }
    },
  };
  return {
    rows, filter, select, query, search, list, setList, detail, inspect,
    open, show, draft, edit, error, busy, reset, results, handlers, counts,
    star: (id: string) => replaceRows(repo.favorite(id)),
    startOver: () => {
      replaceRows(repo.reset());
      reset();
      setList(false);
    },
  };
}
const WorkspaceContext = createContext<ReturnType<
  typeof useProtoWorkspace
> | null>(null);
function useStudio() {
  return useContext(WorkspaceContext)!;
}

function Shell({
  brand,
  space,
  children,
}: {
  brand: string;
  space: string;
  children?: React.ReactNode;
}) {
  const { startOver } = useStudio();
  return (
    <>
      <header>
        <div className="wrap">
          <strong>
            <span className="logo">
              <LibraryBig size={21} />
            </span>
            {brand}
          </strong>
          <span className="space">{space}</span>
          <button
            className="reset"
            onClick={() => {
              if (confirm("恢复初始资料？本地新增的知识库和收藏更改将被清除。"))
                startOver();
            }}
          >
            <RotateCcw size={14} />
            重置示例
          </button>
          <span className="avatar">
            <GraduationCap size={20} />
          </span>
        </div>
      </header>
      <main className="wrap">{children}</main>
    </>
  );
}
function Filters({ placeholder }: { placeholder: string }) {
  const s = useStudio();
  return (
    <div className="filters">
      <nav aria-label="分区">
        {categories.map((tab) => (
          <button
            key={tab}
            aria-pressed={s.filter === tab}
            onClick={() => s.select(tab)}
          >
            {tab === "我的收藏" && <Star size={15} />}
            {tab}
            <small>{s.counts.get(tab) ?? 0}</small>
          </button>
        ))}
      </nav>
      <div className="tools">
        <Input
          allowClear
          aria-label="搜索知识库"
          placeholder={placeholder}
          prefix={<Search size={16} />}
          value={s.query}
          onChange={(e) => s.search(e.target.value)}
        />
        <div className="switch">
          {[LayoutGrid, List].map((Icon, i) => (
            <button
              key={i}
              aria-label={i ? "列表" : "卡片"}
              aria-pressed={s.list === !!i}
              onClick={() => s.setList(!!i)}
            >
              <Icon size={17} />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
function Emblem({ row }: { row: Library }) {
  const position = positions.get(row.id) ?? -1;
  const Icon = artwork[position] ?? LibraryBig;
  return (
    <span className="emblem" data-tone={position % 6}>
      <Icon size={23} strokeWidth={1.7} />
    </span>
  );
}
function Results({ columns, empty }: { columns: number; empty: string }) {
  const s = useStudio();
  if (!s.results.length)
    return (
      <section className="empty">
        <Search size={32} />
        <h2>{empty}</h2>
        <Button onClick={s.reset}>清除筛选</Button>
      </section>
    );
  return (
    <section
      aria-label="知识库列表"
      className={s.list ? "rows" : "grid"}
      style={{ "--columns": columns } as React.CSSProperties}
    >
      {s.results.map((row) => (
        <article key={row.id} data-id={row.id}>
          <Emblem row={row} />
          <h2>
            {hasDetail ? (
              <button onClick={() => s.inspect(row.id)}>{row.name}</button>
            ) : (
              row.name
            )}
          </h2>
          <button
            className="star"
            aria-pressed={row.starred}
            onClick={() => s.star(row.id)}
            aria-label={(row.starred ? "取消收藏" : "收藏") + row.name}
          >
            <Star size={18} fill={row.starred ? "currentColor" : "none"} />
          </button>
          <p>{row.description || "暂无描述"}</p>
          <footer>
            <span>{row.scope}</span>
            {row.kind === "文档" ? (
              <BookOpen size={15} />
            ) : (
              <MessagesSquare size={15} />
            )}
            {row.count} {unit(row)}
            {hasDetail && <ArrowUpRight size={17} />}
          </footer>
        </article>
      ))}
    </section>
  );
}
function Composer({ title, submit }: { title: string; submit: () => void }) {
  const { draft, edit, error, open, show, busy } = useStudio();
  const denied = scenario === "denied" && error.includes("权限");
  return (
    <Modal
      title={title}
      open={open}
      destroyOnHidden
      onCancel={() => {
        if (!busy) show(false);
      }}
      afterOpenChange={(visible) => {
        if (visible) document.getElementById("pa-name")?.focus();
      }}
      footer={
        <>
          <Button disabled={busy} onClick={() => show(false)}>
            取消
          </Button>
          <Button
            data-submit
            type="primary"
            disabled={denied || busy}
            loading={busy}
            onClick={submit}
          >
            {error.includes("超时") ? "重试" : "创建"}
          </Button>
        </>
      }
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!denied && !busy) submit();
        }}
      >
        <label htmlFor="pa-name">知识库名称</label>
        <Input
          id="pa-name"
          autoFocus
          autoComplete="off"
          placeholder="例如，光影实验课"
          maxLength={limit}
          showCount
          value={draft.name}
          disabled={busy}
          onChange={(e) => edit({ ...draft, name: e.target.value })}
        />
        {choices.map(({field,label,options}) => (
          <fieldset key={field} disabled={busy}>
            <legend>{label}</legend>
            <Radio.Group disabled={busy} options={[...options]} value={draft[field]}
              onChange={e => edit({...draft,[field]:e.target.value})}/>
          </fieldset>
        ))}
        <label htmlFor="pa-desc">描述（选填）</label>
        <Input.TextArea
          id="pa-desc"
          rows={3}
          maxLength={200}
          disabled={busy}
          value={draft.description}
          onChange={(e) => edit({ ...draft, description: e.target.value })}
        />
        {error && <div role="alert">{error}</div>}
      </form>
    </Modal>
  );
}
function Inspector({ title }: { title: string }) {
  const { detail, inspect, star, rows } = useStudio();
  const row = rows.find((item) => item.id === detail);
  return (
    <Modal
      title={title}
      open={!!row}
      onCancel={() => inspect("")}
      footer={null}
    >
      {row && (
        <section className="inspector">
          <Emblem row={row} />
          <h2>{row.name}</h2>
          <p>{row.description || "暂无描述"}</p>
          <p>
            {row.scope} · {row.count}{" "}
            {unit(row)}
          </p>
          <Button onClick={() => star(row.id)}>
            {row.starred ? "取消收藏" : "添加收藏"}
          </Button>
        </section>
      )}
    </Modal>
  );
}

function ProtoAgentStudio() {
  const session = useProtoWorkspace();
  const latest = useRef(session.handlers);
  React.useLayoutEffect(() => {
    latest.current = session.handlers;
  });
  const dispatch = React.useMemo(
    () => ({
      "studio.openCreate": () => latest.current["studio.openCreate"](),
      "library.create": () => latest.current["library.create"](),
    }),
    [],
  );
  const { registry } = React.useMemo(() => {
    const customViews = Object.fromEntries((source.custom ?? []).map((item) => [
      item.type,
      ({ props }: { props: Record<string, string> }) => (
        <section className={`proto-custom proto-custom-${item.view.kind}`} data-component={item.type}>
          <h2>{props[item.view.title]}</h2>
          <p>{props[item.view.body]}</p>
        </section>
      ),
    ]));
    return defineRegistry(makeCatalog(source.custom), {
        components: {
          Workspace: ({ props, children }) => (
            <Shell {...props}>{children}</Shell>
          ),
          Heading: ({ props, emit }) => (
            <section className="heading">
              <div>
                <h1>{props.title}</h1>
                <p>{props.subtitle}</p>
              </div>
              <Button
                data-launch
                size="large"
                type="primary"
                icon={<Plus size={17} />}
                onClick={() => emit("press")}
              >
                {props.button}
              </Button>
            </section>
          ),
          Toolbar: ({ props }) => <Filters {...props} />,
          Collection: ({ props }) => <Results {...props} />,
          CreateLibrary: ({ props, emit }) => (
            <Composer {...props} submit={() => emit("submit")} />
          ),
          LibraryDetail: ({ props }) => <Inspector {...props} />,
          ...customViews,
        },
        actions: dispatch,
      });
  }, [dispatch]);
  return (
    <ConfigProvider
      button={{ autoInsertSpace: false }}
      theme={{
        token: {
          colorPrimary: source.theme.accent,
          controlHeight: 38,
          fontFamily: '"Microsoft YaHei",sans-serif',
          borderRadius: 9,
          motion: false,
        },
      }}
    >
      <WorkspaceContext.Provider value={session}>
        <JSONUIProvider registry={registry} handlers={dispatch}>
          <Renderer spec={source.page} registry={registry} />
        </JSONUIProvider>
      </WorkspaceContext.Provider>
    </ConfigProvider>
  );
}
createRoot(document.getElementById("studio")!).render(<ProtoAgentStudio />);
