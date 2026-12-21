# Contributing

Use Python 3.12 and run these checks from the repository root. They require no image service credentials.

~~~sh
python -m pip install -r skills/ppt-deck-builder/scripts/requirements.txt
python skills/industrial-ai-ppt-workflow/scripts/test_plan.py
python -m unittest discover -s tests
~~~

Describe the observed behavior, a synthetic input, and how you verified the result. Do not attach real client material. Keep local API keys out of plans and logs. The offline mock returns a one-pixel placeholder and only exercises the transport and packaging path.

## 维护计划

1. 每次合并验证离线计划、图片页码、顺序和打包。新增后端时加入成功、失败和重试样例。
2. 后续优先记录每张图片对应的计划摘要，检测同页号内容过期，并保留对旧计划的兼容性。
3. 发布前用经授权的测试素材验证真实出图、中文文字和单页重试。记录模型、成本与未通过项目。
