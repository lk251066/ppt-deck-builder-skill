# PPT Deck Builder Skill

[![CI](https://github.com/lk251066/ppt-deck-builder-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/lk251066/ppt-deck-builder-skill/actions/workflows/ci.yml)
[示例 / Examples](examples/grsai_ai_science_deck_micro_modules) · [Issues](https://github.com/lk251066/ppt-deck-builder-skill/issues/new/choose) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

将资料整理成中文幻灯片计划，按页生成、检查、返修，最后导出整页图片式 PPTX。两个 Skill 可以单独安装。下面的离线示例只生成计划文件。

Build image-based PowerPoint decks from Chinese briefs. Review individual pages, retry selected slides and package approved images. Text on image slides is not editable in PowerPoint.

## 工业 AI 方案 · Industrial AI proposals

[工业 AI 方案 Skill](skills/industrial-ai-ppt-workflow/SKILL.md) 可以把车间记录整理成逐页中文提示词。每页写清谁来复核模型结果、出现误判后怎么处理、试点怎么验收。附带[质检和维修交接示例](skills/industrial-ai-ppt-workflow/examples/scenes.json)，均为虚构场景。

**离线试用** 在仓库根目录运行以下命令。需要 Python 3.9+，无需 API Key。请使用新的输出文件名。

~~~sh
python skills/industrial-ai-ppt-workflow/scripts/plan.py skills/industrial-ai-ppt-workflow/examples/scenes.json plan.json
~~~

输出的 plan.json 可交给 ppt-deck-builder 生成图片。脚本能提示部分联系方式、路径和百分比风险，外发前仍须人工核对客户信息和事实依据。

**English** · Turn factory notes into Chinese slide prompts with a human review step and a pilot evaluation on every page. Run the offline example above or install just this skill with the [Vercel Skills CLI](https://github.com/vercel-labs/skills).

~~~sh
npx skills add lk251066/ppt-deck-builder-skill --skill industrial-ai-ppt-workflow
~~~

## 打包前检查 / Packaging

有计划文件时，打包会核对图片与计划的页码。缺页、多余的旧图、重复页码或同一页的两种文件名（如 slide-2.png 和 slide-02.png）都会阻止打包。请核对报错后将需要的图片放进独立目录。没有计划文件时保留按数字顺序打包的行为。

~~~sh
python -m pip install -r skills/ppt-deck-builder/scripts/requirements.txt
python skills/ppt-deck-builder/scripts/build_pptx_from_images.py --indir images --plan plan.json --out reviewed.pptx
~~~

新版生成器会在图片目录保留 `slide_sources.json`，按页记录计划、生成参数和图片的 SHA-256 摘要。请和图片一起保存。修改页面文案、风格或图片后，生成器会在发出请求前列出冲突页。只重做核对过的页面，其他页的记录会保留。生成失败会返回非零状态，损坏的图片不会覆盖原图。

下面用虚构计划和本地占位图演示全过程，不需要 API Key。先运行上面的计划脚本，使用新的输出目录。修改 `plan.json` 的第 2 页后，再运行单页返修命令。

```sh
scripts=skills/ppt-deck-builder/scripts
python "$scripts/generate_from_plan.py" --plan plan.json --outdir mock --provider command --provider-command "python $scripts/provider_mock_png.py"
python "$scripts/generate_from_plan.py" --plan plan.json --outdir mock --start-slide 2 --end-slide 2 --overwrite --provider command --provider-command "python $scripts/provider_mock_png.py"
python "$scripts/build_pptx_from_images.py" --indir mock --plan plan.json --require-sources --out checked.pptx
```

有计划但没有来源记录的旧目录仍可按页码打包，并显示警告。旧图片不会自动获得新计划的来源记录。交付时建议使用 `--plan` 和 `--require-sources`，两者一起使用会拒绝没有记录的图片。切换模型或分辨率时，请用新目录或明确指定要重做的页。外部参考图沿用同一路径且内容改变时，需主动重做关联页。摘要无法判断图片中的文字是否正确。

With `--plan`, packaging checks page numbers, each tracked page's plan and its image bytes. Keep `slide_sources.json` with the images. Generation also checks render settings before reusing files. For a tracked deck, pass `--require-sources` with `--plan` to reject missing records even if all metadata files were lost. Older folders without records get a warning and a numeric check. Review the rendered text and save revisions under new filenames.

## License

The [MIT license](LICENSE) covers original code and Skill documentation owned by the project author. Example images and third-party content are excluded. Third-party components retain their respective terms.

MIT 授权仅覆盖项目作者拥有权利的代码和 Skill 文档，不包括示例图片和第三方内容。

## 中文说明

这是一个可复用的 `ppt-deck-builder` skill 仓库，用来完成“资料整理 -> 页面规划 -> 批量出图 -> 单页返修 -> 打包 PPTX”的整套流程。

仓库实际内容位于 `skills/ppt-deck-builder/`，可以复制到项目级 `skills/` 目录，也可以复制到本机共享 skill 目录中使用。

### 适合做什么

- 把笔记、PDF、Excel、旧 PPT 整理成演示稿结构
- 为每一页生成 page brief 和固定可见文字的出图计划
- 调用可切换图片后端批量生成整套页面
- 只返修问题页，而不是重跑整套
- 把最终图片页面打包为 `.pptx`

这套 skill 更适合“成品图交付型 PPT”，也就是每页直接生成接近成品的页面图，再统一打包进 PowerPoint。

### 默认图片通道

- 默认 provider：`runninghub_g2`
- 默认模型：`rhart-image-g-2`
- 默认文生图接口：`/rhart-image-g-2/text-to-image`
- 带参考图时自动使用图生图接口：`/rhart-image-g-2/image-to-image`
- 备选 provider：`grsai`
- 旧版 RunningHub provider：`runninghub_g31`
- 通用扩展 provider：`command`

如果没有显式指定 provider，流程默认走 `runninghub_g2 + rhart-image-g-2`。

在 `runninghub_g2` 下，这套 workflow 会优先使用 RunningHub G-2.0 新模型。参考样张稳定后，可以适度放开原有的信息密度限制，例如：

- `title + 6-10 small modules + 1 conclusion strip`
- `title + 3-5 explanation panels with longer sentences`

前提仍然是：每个句子都要绑定到一个明确区域，不能变成漂浮的小碎标签。

### 示例页面

下面这几页来自 `grsai_ai_science_deck/full_deck_micro_modules`，用于展示高文字密度页面在白底手绘讲解风格下的实际承载效果。

| slide-01 | slide-04 |
| --- | --- |
| ![slide-01](examples/grsai_ai_science_deck_micro_modules/slide-01.png) | ![slide-04](examples/grsai_ai_science_deck_micro_modules/slide-04.png) |

| slide-06 | slide-08 |
| --- | --- |
| ![slide-06](examples/grsai_ai_science_deck_micro_modules/slide-06.png) | ![slide-08](examples/grsai_ai_science_deck_micro_modules/slide-08.png) |

### 目录结构

```text
skills/
  ppt-deck-builder/
    SKILL.md
    agents/
    assets/
    references/
    scripts/
```

### 安装方式

方式一：复制到项目级 `skills/` 目录

```bash
git clone https://github.com/lk251066/ppt-deck-builder-skill.git ppt-deck-builder-skill
mkdir -p <your-workspace>/skills
cp -R ppt-deck-builder-skill/skills/ppt-deck-builder <your-workspace>/skills/
```

方式二：复制到本机共享 `Codex` skills 目录

```bash
git clone https://github.com/lk251066/ppt-deck-builder-skill.git ppt-deck-builder-skill
mkdir -p ~/.codex/skills
cp -R ppt-deck-builder-skill/skills/ppt-deck-builder ~/.codex/skills/
```

说明：

- 本地克隆目录可以直接改成 `ppt-deck-builder-skill`
- skill 内部说明已经去掉了 `OpenClaw-safe` 这类表述，统一改成更中性的可移植写法

### 运行依赖

进入 `skills/ppt-deck-builder/` 后，需要：

- `bash`
- `python3`
- `requests`
- `python-pptx`

安装依赖：

```bash
python3 -m pip install requests python-pptx
```

### 环境变量

默认路径使用 RunningHub G-2.0：

```bash
export PPT_IMAGE_PROVIDER="runninghub_g2"
export RUNNINGHUB_API_KEY="your_api_key"
```

如果需要切到 GrsAI：

```bash
export PPT_IMAGE_PROVIDER="grsai"
export GRSAI_API_KEY="your_api_key"
```

如果需要切到旧版 RunningHub G31：

```bash
export PPT_IMAGE_PROVIDER="runninghub_g31"
export RUNNINGHUB_API_KEY="your_api_key"
```

如果需要接自定义后端：

```bash
export PPT_IMAGE_PROVIDER="command"
export PPT_IMAGE_PROVIDER_COMMAND="python3 scripts/provider_command_template.py"
```

### 快速开始

```bash
cd skills/ppt-deck-builder
bash scripts/check_env.sh
```

建议的执行顺序：

1. 先确认 audience、目标和页序
2. 先锁定整套 `style_preset`
3. 逐页写 page brief 和可见文字
4. 先跑 reference pack
5. 审核通过后再跑 full batch
6. 用 contact sheet 复查整套
7. 只返修问题页
8. 最后打包为 `.pptx`

### 关键文件

- `skills/ppt-deck-builder/SKILL.md`
- `skills/ppt-deck-builder/assets/page_brief_template.md`
- `skills/ppt-deck-builder/assets/slide_plan_template.json`
- `skills/ppt-deck-builder/references/prompt-rules.md`
- `skills/ppt-deck-builder/references/provider-adapters.md`
- `skills/ppt-deck-builder/references/style-presets.md`
- `skills/ppt-deck-builder/scripts/generate_from_plan.py`
- `skills/ppt-deck-builder/scripts/build_pptx_from_images.py`

### 使用原则

- 不要把“计划写完”当成“PPT 已生成完成”
- 不要跳过 sample pack / reference pack
- 不要在没看完整套联系表之前就直接打包
- 如果是 `runninghub_g2` 或其他强文本模型的密集页，先验证结构稳定，再放开文字量
- 如果用户要手绘讲解感但不要白板边框，优先用 `custom` 的无边框手绘风格，而不是硬套 `whiteboard_handdrawn`

## English

This repository contains a reusable `ppt-deck-builder` skill for image-first PPT production:

`source digestion -> slide planning -> batch image generation -> single-page repair -> PPTX packaging`

The actual skill lives under `skills/ppt-deck-builder/`.

### What It Is Good For

- turning notes, PDFs, spreadsheets, and old decks into a presentation structure
- building page briefs and fixed-text slide plans
- running batch generation through replaceable image providers
- repairing weak slides one by one instead of rerunning the whole deck
- packaging approved slide images into a `.pptx`

It is optimized for finished-image delivery decks rather than heavily editable theme-engineered decks.

### Default Image Path

- default provider: `runninghub_g2`
- default model: `rhart-image-g-2`
- default text-to-image endpoint: `/rhart-image-g-2/text-to-image`
- automatic image-to-image endpoint with reference images: `/rhart-image-g-2/image-to-image`
- alternate built-in provider: `grsai`
- legacy RunningHub provider: `runninghub_g31`
- escape-hatch provider: `command`

If no provider is specified, the workflow defaults to `runninghub_g2 + rhart-image-g-2`.

With `runninghub_g2`, the workflow now uses RunningHub G-2.0 by default. After a stable reference pack, it allows denser slide experiments including:

- `title + 6-10 small modules + 1 conclusion strip`
- `title + 3-5 explanation panels with longer sentences`

The rule still holds that every sentence must belong to one named region instead of floating as micro-label clutter.

### Sample Slides

The following slides come from `grsai_ai_science_deck/full_deck_micro_modules` and show how white-background hand-drawn explanation slides behave with intentionally higher module density.

| slide-01 | slide-04 |
| --- | --- |
| ![slide-01](examples/grsai_ai_science_deck_micro_modules/slide-01.png) | ![slide-04](examples/grsai_ai_science_deck_micro_modules/slide-04.png) |

| slide-06 | slide-08 |
| --- | --- |
| ![slide-06](examples/grsai_ai_science_deck_micro_modules/slide-06.png) | ![slide-08](examples/grsai_ai_science_deck_micro_modules/slide-08.png) |

### Install

Option 1: copy into a workspace-level `skills/` directory

```bash
git clone https://github.com/lk251066/ppt-deck-builder-skill.git ppt-deck-builder-skill
mkdir -p <your-workspace>/skills
cp -R ppt-deck-builder-skill/skills/ppt-deck-builder <your-workspace>/skills/
```

Option 2: copy into a shared local Codex skills directory

```bash
git clone https://github.com/lk251066/ppt-deck-builder-skill.git ppt-deck-builder-skill
mkdir -p ~/.codex/skills
cp -R ppt-deck-builder-skill/skills/ppt-deck-builder ~/.codex/skills/
```

Notes:

- your local clone directory does not need to
- the skill docs now use neutral portable-path wording instead of `OpenClaw-safe` labels

### Requirements

- `bash`
- `python3`
- `requests`
- `python-pptx`

Install Python dependencies if needed:

```bash
python3 -m pip install requests python-pptx
```

### Environment

Default RunningHub G-2.0 path:

```bash
export PPT_IMAGE_PROVIDER="runninghub_g2"
export RUNNINGHUB_API_KEY="your_api_key"
```

GrsAI fallback:

```bash
export PPT_IMAGE_PROVIDER="grsai"
export GRSAI_API_KEY="your_api_key"
```

Legacy RunningHub G31 fallback:

```bash
export PPT_IMAGE_PROVIDER="runninghub_g31"
export RUNNINGHUB_API_KEY="your_api_key"
```

Custom adapter mode:

```bash
export PPT_IMAGE_PROVIDER="command"
export PPT_IMAGE_PROVIDER_COMMAND="python3 scripts/provider_command_template.py"
```

### Recommended Workflow

1. define audience, goal, and page sequence
2. lock one deck-level style preset
3. write page briefs and approved text
4. run a reference pack first
5. run the full batch after the sample is stable
6. review the whole deck through contact sheets
7. rerun only failed slides
8. package only after review approval

### Core Files

- `skills/ppt-deck-builder/SKILL.md`
- `skills/ppt-deck-builder/assets/page_brief_template.md`
- `skills/ppt-deck-builder/assets/slide_plan_template.json`
- `skills/ppt-deck-builder/references/prompt-rules.md`
- `skills/ppt-deck-builder/references/provider-adapters.md`
- `skills/ppt-deck-builder/references/style-presets.md`
- `skills/ppt-deck-builder/scripts/generate_from_plan.py`
- `skills/ppt-deck-builder/scripts/build_pptx_from_images.py`

### Guardrails

- do not treat plan writing as deck completion
- do not skip the sample / reference-pack step
- do not package before reviewing the whole image set
- if you use dense `runninghub_g2` pages or another strong text-capable model, prove structure stability before pushing density
- if the user wants hand-drawn explanation without visible whiteboard borders, prefer a borderless `custom` brief over forcing `whiteboard_handdrawn`
