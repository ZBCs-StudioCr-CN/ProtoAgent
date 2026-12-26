import { defineCatalog } from "@json-render/core";
import { schema } from "@json-render/react/schema";
import { z } from "zod";

const label = z
  .string()
  .min(1)
  .max(80)
  .refine((s) => s === s.trim());
const key = z.string().regex(/^[A-Za-z][A-Za-z0-9_-]{0,47}$/);
export const scopes = ["课程", "案例", "个人"] as const;
export const draftSchema = (limit: number) =>
  z.strictObject({
    name: z.string().trim().min(1).max(limit),
    description: z.string().trim().max(200),
    kind: z.enum(["文档", "问答"]),
    scope: z.enum(scopes),
  });
export const libraryRecord = draftSchema(80).extend({
  id: key,
  count: z.number().int().nonnegative(),
  starred: z.boolean(),
});
export type Draft = z.infer<ReturnType<typeof draftSchema>>;
export type Library = z.infer<typeof libraryRecord>;

export const parts = {
  Workspace: {
    description: "工作台与本机数据",
    props: z.strictObject({ brand: label, space: label }),
    slots: ["default"],
  },
  Heading: {
    description: "页面标题和新建入口",
    props: z.strictObject({ title: label, subtitle: label, button: label }),
    events: ["press"],
  },
  Toolbar: {
    description: "搜索、分区和收藏筛选、卡片与列表",
    props: z.strictObject({ placeholder: label }),
  },
  Collection: {
    description: "知识库集合、收藏和空态",
    props: z.strictObject({ columns: z.int().min(1).max(4), empty: label }),
  },
  CreateLibrary: {
    description: "创建表单、重名与失败重试",
    props: z.strictObject({ title: label }),
    events: ["submit"],
  },
  LibraryDetail: {
    description: "详情和收藏同步",
    props: z.strictObject({ title: label }),
  },
};
const actions = {
  "studio.openCreate": { description: "打开表单" },
  "library.create": { description: "提交已校验草稿并显示新记录" },
};
export const customComponent = z.strictObject({
  type: key,
  version: z.string().regex(/^\d+\.\d+\.\d+$/),
  description: label,
  fields: z.record(key, z.strictObject({ label, maxLength: z.int().min(1).max(500) })),
  view: z.strictObject({ kind: z.enum(["panel", "banner"]), title: key, body: key }),
});
export type CustomComponent = z.infer<typeof customComponent>;
export function componentDefinitions(custom: CustomComponent[] = []) {
  const dynamic: Record<string, { description: string; props: z.ZodType<Record<string,string>> }> = {};
  for (const item of custom) {
    if (Object.hasOwn(parts, item.type) || Object.hasOwn(dynamic, item.type))
      throw Error("Duplicate component type: " + item.type);
    if (!Object.keys(item.fields).length || !item.fields[item.view.title] || !item.fields[item.view.body])
      throw Error("Invalid component fields: " + item.type);
    dynamic[item.type] = {
      description: item.description,
      props: z.strictObject(Object.fromEntries(Object.entries(item.fields).map(([name, field]) =>
        [name, z.string().trim().min(1).max(field.maxLength)]))) as z.ZodType<Record<string,string>>,
    };
  }
  return { ...parts, ...dynamic } as Record<string, { description: string; props: z.ZodType<any> }>;
}
export function makeCatalog(custom: CustomComponent[] = []) {
  return defineCatalog(schema, { components: componentDefinitions(custom), actions });
}
export const protoCatalog = makeCatalog();
const base = ["Heading", "Toolbar", "Collection", "CreateLibrary"];
export const templates = { library: [...base, "LibraryDetail"], compact: base };
const bindings: Record<string, Record<string, string>> = {
  Heading: { press: "studio.openCreate" },
  CreateLibrary: { submit: "library.create" },
};
export function catalogEntries(custom: CustomComponent[] = []) {
  return Object.entries(componentDefinitions(custom)).map(([type, item]) => ({
    type,
    description: item.description,
    props: z.toJSONSchema(item.props),
    events: bindings[type] ?? {},
    templates: Object.keys(templates).filter(
      (k) =>
        type === "Workspace" || custom.some((item) => item.type === type) ||
        templates[k as keyof typeof templates].includes(type),
    ),
  }));
}
const element = z.strictObject({
  type: key,
  props: z.record(key, z.unknown()),
  children: z.array(key).optional(),
  on: z
    .record(
      key,
      z.strictObject({
        action: z.enum(Object.keys(actions) as (keyof typeof actions)[]),
      }),
    )
    .optional(),
});
const contract = z.strictObject({
  project: z.strictObject({
    id: key,
    entry: key,
    seed: key,
    template: z.enum(["library", "compact"]),
  }),
  requirements: z.strictObject({
    id: key,
    role: label,
    goal: label,
    precondition: label,
    success: label,
    excluded: z.array(label),
    unconfirmed: z.array(label),
    evidence: label,
    nodes: z.array(key),
    action: z.literal("library.create"),
    cases: z.tuple([
      z.literal("blank"),
      z.literal("duplicate"),
      z.literal("create"),
      z.literal("pending"),
      z.literal("failure"),
      z.literal("reload"),
    ]),
  }),
  theme: z.strictObject({ accent: z.string().regex(/^#[0-9a-fA-F]{6}$/) }),
  actions: z.strictObject({
    nameLimit: z.int().min(1).max(80),
    delayMs: z.int().min(100).max(3000),
    input: z.tuple([
      z.literal("name"),
      z.literal("description"),
      z.literal("kind"),
      z.literal("scope"),
    ]),
    unique: z.literal("collection"),
  }),
  fixtures: z.array(libraryRecord).min(1),
  custom: z.array(customComponent).optional(),
  page: z.strictObject({ root: key, elements: z.record(key, element) }),
});
export type ProtoProject = z.infer<typeof contract>;
export function validateProject(input: unknown) {
  const data = contract.parse(input);
  const definitions = componentDefinitions(data.custom);
  const { elements, root } = data.page;
  const visited = new Set<string>();
  function visit(id: string) {
    const node = elements[id];
    if (!Object.hasOwn(elements, id) || visited.has(id))
      throw Error("Invalid or repeated reference: " + id);
    visited.add(id);
    const definition = definitions[node.type];
    if (!definition) throw Error("Unknown component type: " + node.type);
    definition.props.parse(node.props);
    const events = bindings[node.type] ?? {};
    if (
      Object.keys(events).length !== Object.keys(node.on ?? {}).length ||
      Object.entries(events).some(
        ([event, action]) => node.on?.[event]?.action !== action,
      )
    )
      throw Error("Invalid action binding: " + id);
    if (node.children && node.type !== "Workspace")
      throw Error("Unexpected slot: " + id);
    for (const child of node.children ?? []) visit(child);
  }
  visit(root);
  if (visited.size !== Object.keys(elements).length)
    throw Error("Orphaned component");
  const layout = elements[root];
  const slots = layout.children?.map((id) => elements[id].type);
  if (
    layout.type !== "Workspace" ||
    slots?.slice(0, templates[data.project.template].length).join() !== templates[data.project.template].join() ||
    slots.slice(templates[data.project.template].length).some((type) =>
      !data.custom?.some((item) => item.type === type))
  )
    throw Error("Template mismatch");
  const refs = data.requirements.nodes.map((id) => elements[id]?.type);
  if (refs.join() !== "Heading,CreateLibrary,Collection")
    throw Error("Invalid requirement references");
  for (const field of ["id", "name"] as const)
    if (
      new Set(data.fixtures.map((item) => item[field])).size !==
      data.fixtures.length
    )
      throw Error("Duplicate fixture " + field);
  return data;
}
