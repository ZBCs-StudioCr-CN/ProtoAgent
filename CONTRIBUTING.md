# 反馈与复现

[报告问题](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new?template=bug.yml) · [提出场景](https://github.com/ZBCs-StudioCr-CN/ProtoAgent/issues/new?template=workflow.yml) · [测试说明](docs/guide.md#画板测试)

最有帮助的反馈通常能回答三个问题。你让 AI 完成什么任务，期望它怎么编辑组件，在哪一步遇到差异？

- 画板问题请给出最小项目、页面 ID、目标格式和预期跳转。
- 交接包问题请说明工程版本、布局、异常文件和重建结果。
- Studio v2 问题请说明使用的模板、视口、操作顺序以及是否允许本地存储。
- 独立格式转换问题或跨工具需求请注明源工具与版本、目标工具与版本，分别列出必须保留的布局、交互和数据行为。
- 使用演示数据复现。公开提交前删除账号、公司资料、本机路径、令牌、编译日志和完整客户工程。

本地修改后运行 `npm test`、`python -m unittest discover -s test -v` 和受影响的浏览器场景。文档或源码新增文件时，同步复核 `tools/release.py` 的打包清单。当前自有代码许可待定，建议先通过 Issue 讨论改动范围。
