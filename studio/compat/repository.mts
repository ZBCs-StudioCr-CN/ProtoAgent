import {
  draftSchema,
  libraryRecord,
  type Draft,
  type Library,
  type ProtoProject,
} from "./catalog.mts";

export interface LibraryRepository {
  list(): Library[];
  create(input: Draft): Promise<Library>;
  favorite(id: string): Library[];
  reset(): Library[];
}

export function openProtoCollection(
  data: ProtoProject,
  scenario: string,
): LibraryRepository {
  const key = ["protoagent", data.project.id, data.project.seed, scenario].join(
    ":",
  );
  const parse = libraryRecord.array();
  const validate = draftSchema(data.actions.nameLimit);
  let rows = data.fixtures;
  let attempts = 0;
  let locked = false;
  try {
    const cached = localStorage.getItem(key);
    if (cached) rows = parse.parse(JSON.parse(cached));
  } catch {
    /* unavailable storage falls back to a session */
  }
  function persist(next: Library[]) {
    try {
      localStorage.setItem(key, JSON.stringify(next));
    } catch {
      /* session only */
    }
    rows = next;
    return rows;
  }
  return {
    list: () => rows,
    reset: () => {
      attempts = 0;
      return persist(data.fixtures);
    },
    favorite: (id) =>
      persist(
        rows.map((item) =>
          item.id === id ? { ...item, starred: !item.starred } : item,
        ),
      ),
    async create(input) {
      if (locked) throw Error("正在保存，请稍候");
      const draft = validate.parse(input);
      locked = true;
      try {
        await new Promise((resolve) =>
          setTimeout(resolve, data.actions.delayMs),
        );
        if (scenario === "denied")
          throw Error("当前身份没有创建权限，请联系管理员");
        if (scenario === "timeout" && !attempts++)
          throw Error("保存超时，请重试");
        if (rows.some((item) => item.name === draft.name))
          throw Error("名称已存在，请换一个名称");
        const item: Library = {
          ...draft,
          id: "pa-" + crypto.randomUUID(),
          count: 0,
          starred: false,
        };
        persist([item, ...rows]);
        return item;
      } finally {
        locked = false;
      }
    },
  };
}
