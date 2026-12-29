# 画板与 Sketch 文件交接

[项目首页](../README.md) · [安装与用法](guide.md)

## 多格式导出

以下命令在含适配器的仓库根目录运行。将 `$p` 指向已有的 v1 画板工程。

```powershell
$p = 'work/project.json'
python proto.py check $p
python proto.py inspect $p
python -m adapters export $p --format sketch --out work/design
python proto.py export $p --format pdf --out work/review
python proto.py export $p --format svg --out work/vector
python proto.py export $p --format dev --out work/dev
```

| 使用角色 | 交付文件 | 可继续的工作 |
| --- | --- | --- |
| 下一位 AI 或产品负责人 | project.json 和已有的 .history | 组件、实例参数、颜色、页面跳转、流程和版本 |
| 设计师 | prototype.sketch | 每个页面一块画板，按实例分组。可改文字与形状，按钮含画板目标。图标是位图，实例展开为分组，表单为视觉示意 |
| 评审者 | review.pdf | 检查页面布局与跳转目标 |
| 其他设计工具 | 每页一份 SVG | 继续调整文字和图形，字体和图层保留程度取决于导入工具 |
| 开发者 | dev 目录 | 用 React 渲染并接入业务动作 |

设计工具重新生成图层 ID 或移除版本信息后，文字修改将无法自动匹配原工程。原生 FIG、XD、JSD 文件不能直接读取。Axure RP 9 的可选读取与导出见[手册](guide.md#rp9-二进制文件)。

## 单画板导入

```powershell
$f = 'work/design/prototype.sketch'
$boards = (python -m adapters sketch-inspect $f | ConvertFrom-Json).artboards
$boards | Select-Object id,name
$draft = 'work/import/project.json'
python -m adapters sketch-import $draft --file $f --board $boards[0].id
```

预演结果中的 `issues` 列出简化或省略的内容。使用 `--apply` 可将选中的画板写入新工程，已有文件不会被覆盖。

```powershell
python -m adapters sketch-import $draft --file $f --board $boards[0].id --apply
python proto.py check $draft
python proto.py export $draft --format png
```

- `sketch-inspect` 读取传统 artboard 的 ID、尺寸、图层计数、本地符号使用情况和常用颜色、字体与同名分组。样式统计来自画板及普通分组的可解析图层，不展开所有符号。使用次数只能作为线索。
- `sketch-import` 默认预演。保留基础矩形、文字、纯色以及可解析的本地 Symbol，嵌套实例的文字可以单独改。结构变化可能拆成多个定义。普通组按坐标展开，非圆形椭圆近似为圆角矩形。
- 一次只读取一块画板。图片、复杂路径、外部符号和跨画板导航等可能省略，字体、渐变、蒙版、自动布局和多行排版可能变化。导入结果可通过预览图和报告核对。文件需包含可识别的 artboard 和独立页面 JSON。

## 单行文字回读

将修改了文字的文件另存为 `work/design/edited.sketch`。以下命令生成修改列表，将预演范围限定在 `home`。使用时替换为实际允许修改的页面 ID。

```powershell
$proposal = python -m adapters sketch-text-patch $p --file work/design/edited.sketch --out work/edits.json | ConvertFrom-Json
$proposal.affected
python proto.py patch $p --file work/edits.json --expected $proposal.expected --allow home
```

`sketch-text-patch` 只生成操作列表，`--out` 需要指定新文件。若有变更，审核通过后可在 `patch` 命令后加 `--apply` 保存。

回读只提议单行文案变更。按源版本和文字图层 ID 定位，忽略样式与位置变化。过期版本、缺失或重复的文字层、共享字段的相互矛盾修改会被拒绝。两个地方刚好用了相同文案，并不代表它们绑定同一个字段。正式更名时需核对引用同一字段的所有页面。

## 兼容性

格式参考 [Sketch 文件结构](https://github.com/sketch-hq/sketch-document)。字体、布局和跳转效果需在目标客户端复核。
