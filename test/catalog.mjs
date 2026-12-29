import { test } from "node:test";
import assert from "node:assert/strict";
import source from "../studio/compat/blueprint.json" with { type: "json" };
import {
  validateProject,
  catalogEntries,
  draftSchema,
} from "../studio/compat/catalog.mts";
import { openProtoCollection } from "../studio/compat/repository.mts";
import fs from "node:fs";

test("Studio exposes its six components and registered actions", () => {
  assert.equal(catalogEntries().length, 6);
  assert.equal(
    validateProject(source).page.elements.create.on.submit.action,
    "library.create",
  );
});

test("Studio validates imported declarative components", () => {
  const component = JSON.parse(fs.readFileSync("example/course-notice.json", "utf8"));
  const project = structuredClone(source);
  project.custom = [component];
  project.page.elements.notice = { type: "CourseNotice", props: { title: "提醒", body: "正文" } };
  project.page.elements.workspace.children.push("notice");
  assert.equal(validateProject(project).page.elements.notice.type, "CourseNotice");
  assert.equal(catalogEntries(project.custom).length, 7);
  project.page.elements.notice.props.body = "";
  assert.throws(() => validateProject(project));
});
test("Only the compact template can omit details", () => {
  const data = structuredClone(source);
  delete data.page.elements.detail;
  data.page.elements.workspace.children.pop();
  assert.throws(() => validateProject(data));
  data.project.template = "compact";
  validateProject(data);
});
test("Reject unresolved references, orphaned nodes, unexpected handlers and properties", () => {
  for (const change of [
    (p) => p.page.elements.workspace.children.push("workspace"),
    (p) => p.page.elements.workspace.children.push("title"),
    (p) => p.page.elements.workspace.children.pop(),
    (p) => p.page.elements.workspace.children.push("missing"),
    (p) => (p.page.elements.results.type = "External"),
    (p) => (p.page.elements.create.on.submit.action = "studio.openCreate"),
    (p) => delete p.page.elements.create.on,
    (p) => (p.page.elements.results.props.columns = 7),
    (p) => (p.page.elements.title.props.html = "invalid"),
    (p) => (p.requirements.nodes[0] = "missing"),
    (p) => p.actions.input.push("account"),
    (p) => (p.fixtures[0].id = p.fixtures[1].id),
  ]) {
    const data = structuredClone(source);
    change(data);
    assert.throws(() => validateProject(data), String(change));
  }
});
test("Only one in-flight write is accepted and unexpected fields fail closed", async () => {
  const repo = openProtoCollection(source, "normal");
  const input = { name: "资料", description: "", scope: "个人", kind: "问答" };
  assert.throws(() => draftSchema(32).parse({ ...input, owner: "other" }));
  const first = repo.create(input);
  await assert.rejects(repo.create(input), /正在保存/);
  const saved = await first;
  assert.equal(repo.list()[0].id, saved.id);
  assert.equal(repo.list().length, source.fixtures.length + 1);
});
