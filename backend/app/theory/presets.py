"""Literary theory schools, narrative structure options, and AI comic-drama visual style presets."""

from __future__ import annotations

from typing import Any

LITERARY_SCHOOLS: list[dict[str, Any]] = [
    {
        "id": "mckee_cinema",
        "name": "麦基《故事》强冲突流",
        "theorists": "亚里士多德《诗学》 / 罗伯特·麦基 / 约翰·特鲁比",
        "summary": "每场戏必须完成价值电荷翻转；通过期望与结果的鸿沟、两难危机和道德论证拉满张力，极度契合类型小说与漫剧。",
        "rules": [
            "每个核心场景必须显式翻转价值电荷（如 信任+ → 猜忌-），避免无变化水戏。",
            "制造期望与结果的鸿沟（Gap），用必然但意外的转折推进剧情。",
            "在转折高点引入两难危机（不可兼得的两善或两恶抉择）。",
        ],
        "prompt_directive": (
            "遵循麦基《故事》与亚里士多德《诗学》：严格执行场景价值电荷翻转、"
            "鸿沟设计、因果必然律与两难危机，杜绝机械降神。"
        ),
    },
    {
        "id": "oriental_tapestry",
        "name": "东方评点与群像演义流",
        "theorists": "金圣叹 / 脂砚斋 / 毛宗岗 / 东方起承转合",
        "summary": "讲究草蛇灰线、伏脉千里，善用横云断山（留白断章）与犯中求避（类似冲突绝不重复写法），兼顾群像气韵与起承转合。",
        "rules": [
            "核心物象与暗语执行草蛇灰线布局，至少提前两场埋设并二次强化。",
            "同类博弈场次遵守犯中求避原则，变化机位、环境或心理筹码。",
            "在情绪将溢未溢处横云断山收尾，留出余韵与集尾悬念。",
        ],
        "prompt_directive": (
            "遵循金圣叹、脂砚斋评点学与起承转合（Kishōtenketsu）：善用草蛇灰线、"
            "横云断山、犯中求避与东方白描留白。"
        ),
    },
    {
        "id": "bakhtin_polyphony",
        "name": "俄式复调与心理深潜流",
        "theorists": "巴赫金复调小说 / 斯坦尼斯拉夫斯基 / 弧光创伤理论",
        "summary": "拒绝把角色当成作者传声筒，赋予每个主要角色独立而自洽的价值立场；对白重在潜台词、回避与道德撕裂。",
        "rules": [
            "每位主角都必须拥有自洽的谎言（Lie）与创伤（Ghost），对白严禁直白说教。",
            "严格分离内心潜台词与外在言行，让停顿、视线和顾左右而言他承载情绪。",
            "允许角色基于自身逻辑反抗既定大纲，触发涌现分叉。",
        ],
        "prompt_directive": (
            "遵循巴赫金复调小说理论与斯坦尼斯拉夫斯基潜台词体系：每个角色都是独立意识主体，"
            "台词表面克制而暗流汹涌，禁止廉价和解与工具人说教。"
        ),
    },
    {
        "id": "hardboiled_mystery",
        "name": "硬核悬疑与推理流",
        "theorists": "希区柯克悬念律 / 范·达因公平原则 / 认识论信息雾",
        "summary": "把信息不对称与戏剧反讽推到极致：谁知道什么、谁被误导都被精确记账，所有线索公平投放且符合物理/医学/制度常识。",
        "rules": [
            "严格执行认识论信息雾隔离，角色绝不可能引用未知情报。",
            "至少保持一项观众知晓而角色不知的戏剧反讽，持续制造压迫感。",
            "器物、时间差、伤痕与暗语必须经得起逻辑回溯检验。",
        ],
        "prompt_directive": (
            "遵循希区柯克悬念律与公平推理原则：严控认识论信息差，利用误判与戏剧反讽推进悬念，"
            "所有细节线索必须自洽可回溯。"
        ),
    },
    {
        "id": "historical_realism",
        "name": "考据写实与冰山流",
        "theorists": "罗兰·巴特真实效果 / 海明威冰山理论 / 桑德森法则",
        "summary": "考据做到 100%，正文露出不超过 15%。绝不掉书袋贴百科，而是把真实工艺、制度与生活习惯化为感官切片与动作惯性。",
        "rules": [
            "每场戏仅投放 2–3 个刀锋级感官细节（器物触感、气味、光照、行业禁忌）。",
            "零容忍时代穿帮与现代心理学/职场流行语入侵古风或历史语境。",
            "所有世界观或考据演绎一旦被选用，即刻升格为全书硬锚点。",
        ],
        "prompt_directive": (
            "遵循罗兰·巴特真实效果与海明威冰山理论：严守时代红线，考据 100% 呈现 ≤ 15%，"
            "以器物、光影、气味与动作习惯承载真实感，禁止说明文式科普。"
        ),
    },
]

VISUAL_STYLE_PRESETS: list[dict[str, str]] = [
    {
        "id": "guofeng_impasto",
        "name": "新国风电影厚涂",
        "aspect_ratio": "16:9",
        "style_prompt_zh": "新国风电影厚涂插画质感，宋明工笔骨法融合电影体积光，低饱和青灰与冷墨蓝基底，胶片颗粒与细腻材质肌理",
        "style_prompt_en": (
            "Chinese cinematic painterly impasto illustration, Song-Ming refined linework, "
            "volumetric rim lighting, muted slate-indigo and ink-blue palette, subtle 35mm film grain, "
            "ultra-detailed fabric and architectural textures"
        ),
        "negative_prompt": (
            "lowres, blurry, watermark, signature, extra fingers, deformed hands, bad anatomy, "
            "modern clothing, neon clutter, plastic skin, text overlay, speech bubble"
        ),
    },
    {
        "id": "ink_cinematic",
        "name": "暗调水墨工笔电影感",
        "aspect_ratio": "16:9",
        "style_prompt_zh": "暗调水墨工笔与现代电影构图结合，宣纸微肌理，冷墨与绛红点缀，留白克制，强明暗剪影对比",
        "style_prompt_en": (
            "dark cinematic Chinese ink-wash gongbi painting, subtle xuan paper texture, "
            "charcoal ink with restrained crimson wax accents, dramatic chiaroscuro silhouettes, "
            "minimal negative space, feature animation concept art"
        ),
        "negative_prompt": (
            "lowres, overexposed, glossy 3d plastic, neon colors, watermark, text, deformed anatomy, "
            "extra limbs, cluttered background"
        ),
    },
    {
        "id": "anime_cel",
        "name": "剧场版日系赛璐璐光影",
        "aspect_ratio": "16:9",
        "style_prompt_zh": "剧场版动画电影级赛璐璐上色，锐利线稿，细腻背景手绘美术，通透丁达尔光束，微弱色散与电影景深",
        "style_prompt_en": (
            "theatrical anime feature film cel shading, crisp expressive lineart, painterly matte background, "
            "dramatic Tyndall light beams, shallow depth of field, cinematic composition, subtle chromatic aberration"
        ),
        "negative_prompt": (
            "chibi, lowres, messy sketch, extra fingers, bad hands, watermark, logo, subtitles, "
            "3d doll face, washed out contrast"
        ),
    },
    {
        "id": "noir_comic",
        "name": "美漫暗黑硬派高反差",
        "aspect_ratio": "16:9",
        "style_prompt_zh": "硬派暗黑悬疑漫画风格，大面积纯黑块面排线，冷蓝雨夜高光与局部暖灯反差，镜头张力极强",
        "style_prompt_en": (
            "hardboiled noir graphic novel illustration, bold ink shadows and crosshatching, "
            "high-contrast cold slate-blue moonlight with amber practical light accents, dynamic comic framing"
        ),
        "negative_prompt": (
            "pastel cute style, lowres, blurry lines, watermark, text bubble, caption box, "
            "extra fingers, bad proportions, plastic rendering"
        ),
    },
    {
        "id": "photoreal_3d",
        "name": "电影级写实 CG / UE5",
        "aspect_ratio": "16:9",
        "style_prompt_zh": "虚幻引擎 5 电影级写实 CG 渲染，次表面皮肤散射，真实织物纤维与烟尘粒子，变形宽银幕镜头质感",
        "style_prompt_en": (
            "photorealistic cinematic CG render, Unreal Engine 5 quality, subsurface skin scattering, "
            "authentic woven fabric and dust motes, anamorphic cinema lens bokeh, grounded physical lighting"
        ),
        "negative_prompt": (
            "uncanny plastic face, cartoon, lowpoly, blurry, watermark, text, extra fingers, "
            "distorted limbs, over-saturated HDR"
        ),
    },
]

NARRATIVE_OPTIONS: dict[str, list[dict[str, str]]] = {
    "pov_modes": [
        {
            "id": "single_limited",
            "name": "单视角限制聚焦",
            "theory": "热奈特内聚焦",
            "desc": "全程紧贴一位主角的感官与误解，沉浸感与悬念最强，非常适合新人与单线推理。",
        },
        {
            "id": "multi_pov",
            "name": "多视点切换 (Multi-POV)",
            "theory": "巴赫金复调 / 群像交错",
            "desc": "不同场次切换不同角色视角，自然制造信息差与戏剧反讽，适合权谋与史诗。",
        },
        {
            "id": "rashomon_unreliable",
            "name": "罗生门 / 不可靠叙述",
            "theory": "热奈特重复频率",
            "desc": "同一事件经不同当事人重述而出现微妙偏差，适合高智商悬疑与心理博弈。",
        },
        {
            "id": "omniscient",
            "name": "节制全知视角",
            "theory": "古典演义评书体",
            "desc": "叙述者可俯瞰多线局势，但严守冰山留白，绝不提前剧透核心底牌。",
        },
    ],
    "timeline_modes": [
        {
            "id": "chronological",
            "name": "顺叙递进",
            "desc": "严格按因果时间推进，清晰利落、节奏紧凑。",
        },
        {
            "id": "dual_strand",
            "name": "明暗双线并进",
            "desc": "A 线行动线与 B 线暗查/对手线交替剪辑，互相施压与照应。",
        },
        {
            "id": "parallel_eras",
            "name": "古今双时空对照",
            "desc": "两条相隔数年的时间轨并行交织，往事因果不断击穿当下。",
        },
        {
            "id": "in_medias_res",
            "name": "开篇倒叙强钩子",
            "desc": "第一幕直抛危机高潮现场，随即回切事件起因，漫剧 3 秒吸睛利器。",
        },
        {
            "id": "intercalated_flashbacks",
            "name": "碎片化插叙",
            "desc": "当下博弈中触发关键记忆闪回，逐步补齐创伤与动机拼图。",
        },
        {
            "id": "circular",
            "name": "首尾环形闭环",
            "desc": "结局镜头呼应开篇意象，但价值电荷与人物认知已彻底反转。",
        },
    ],
    "structure_skeletons": [
        {
            "id": "mckee_three_act",
            "name": "麦基三幕递增骨架",
            "desc": "激励事件 → 进展纠葛 → 中点假胜利/反转 → 灵魂暗夜危机 → 高潮抉择。",
        },
        {
            "id": "kishotenketsu",
            "name": "东方起承转合",
            "desc": "起势铺陈 → 承接深化 → 异质视角“转” → 余韵汇聚“合”，擅长意境转折。",
        },
        {
            "id": "classical_episodic",
            "name": "章回草蛇灰线",
            "desc": "每回自成微型起落，暗线物象跨回呼应，适合长篇群像与连载。",
        },
        {
            "id": "short_drama_hooks",
            "name": "漫剧高密度钩子集结构",
            "desc": "每集前 3 秒抛视觉/危机钩子，中段一次小反转，结尾强卡点留悬念。",
        },
    ],
}

STARTER_INSPIRATIONS: list[dict[str, str]] = [
    {
        "label": "晚明漕运暗案",
        "seed": "一名能听出青瓷暗裂与劣银成色的落第账房，在封河前夜奉命盘查沈没的漕粮银船，却发现押运旧友袖口沾着不该存在的西域朱砂。",
    },
    {
        "label": "民国电报局双线",
        "seed": "1936 年冬雨的上海电报局，白班译电员与夜班修线工从未谋面，却在同一段加密摩斯码里互相伪造了一份足以救人或杀人的假电文。",
    },
    {
        "label": "志怪榫卯诡楼",
        "seed": "一位失去左耳听觉的老木匠受雇修复荒山里的七层木塔，每修好一道榫卯，塔内保存的失踪者旧影就会倒退一日。",
    },
    {
        "label": "近未来记忆典当",
        "seed": "在允许典当痛觉与愧疚的港城，一名快失忆的遗物鉴定师接下了一笔古董怀表买卖，表盖内侧刻着她自己尚未做出的证词。",
    },
]


BOOK_SCALE_PRESETS: list[dict[str, Any]] = [
    {
        "id": "short_story",
        "name": "短篇 / 漫剧单季",
        "target_total_words": 15000,
        "planned_chapters": 10,
        "batch_chapters": 6,
        "chapter_word_target": 1500,
        "desc": "约 1.5 万字 · 10 章 · 单章 1,500 字，紧凑强钩子。",
    },
    {
        "id": "novella",
        "name": "中篇精炼",
        "target_total_words": 60000,
        "planned_chapters": 24,
        "batch_chapters": 6,
        "chapter_word_target": 2500,
        "desc": "约 6 万字 · 24 章 · 单章 2,500 字，起承转合饱满。",
    },
    {
        "id": "novel_standard",
        "name": "标准长篇",
        "target_total_words": 180000,
        "planned_chapters": 60,
        "batch_chapters": 6,
        "chapter_word_target": 3000,
        "desc": "约 18 万字 · 60 章 · 单章 3,000 字，场景与群像舒展。",
    },
    {
        "id": "serial_epic",
        "name": "长篇连载 / 史诗",
        "target_total_words": 600000,
        "planned_chapters": 160,
        "batch_chapters": 6,
        "chapter_word_target": 3500,
        "desc": "约 60 万字 · 160 章 · 单章 3,500 字，分卷滚雪球扩展。",
    },
]

PROSE_STYLE_PRESETS: list[dict[str, str]] = [
    # 写实与年代
    {
        "id": "era_vernacular",
        "name": "年代市井写实",
        "category": "写实与年代",
        "reference_flavor": "老舍 / 大江大河质感",
        "desc": "扎实生活肌理，保留年代口语与地方神韵，重视票证、器物、气味与烟火质感。",
        "directive": "文风采用年代市井写实：语言有呼吸与生活糙感，对话契合年代身份与地方神韵，环境气候与器物细节自然铺陈。",
    },
    {
        "id": "panoramic_realism",
        "name": "全景史诗现实主义",
        "category": "写实与年代",
        "reference_flavor": "巴尔扎克 / 白鹿原式",
        "desc": "宏阔社会截面与精细环境建筑描写，把个体命运嵌进时代、制度与地域肌理里。",
        "directive": "文风采用全景史诗现实主义：开篇稳重铺陈时代环境、建筑空间、人群秩序与历史背景，由宏观推向个体冲突。",
    },
    {
        "id": "industrial_hardcore",
        "name": "硬核科技与工业纪实",
        "category": "写实与年代",
        "reference_flavor": "技术推演 / 机械质感",
        "desc": "精密克制的工艺流程、物理约束与行业术语，用真实机械细节和制度成本撑起信服力。",
        "directive": "文风采用硬核科技与工业纪实：细写工序、仪表、声响、材质损耗与真实物理/制度约束，避免空洞炫技与伪科幻。",
    },
    # 古典与东方
    {
        "id": "classical_baihua",
        "name": "古典评点与明清白话",
        "category": "古典与东方",
        "reference_flavor": "红楼 / 水浒人情世态",
        "desc": "句式匀停典雅又不失市井鲜活，重礼制器物、席间话锋与草蛇灰线。",
        "directive": "文风融合古典明清白话与评点美学：器物服饰讲究法度，对话暗藏机锋与世态人情，起落有致、善留伏笔。",
    },
    {
        "id": "poetic_wuxia",
        "name": "写意江湖与东方气韵",
        "category": "古典与东方",
        "reference_flavor": "山水留白 / 人物风骨",
        "desc": "意象凝练、动静反差鲜明，善以风雪灯影、茶烟刀意烘托人物孤寂与侠气。",
        "directive": "文风采用写意东方气韵：借景抒情、以虚写实，强调光影风物与招式/动作之间的留白张力，语言有金石声韵。",
    },
    {
        "id": "weird_folklore",
        "name": "志怪幽微与民俗诡异",
        "category": "古典与东方",
        "reference_flavor": "阴湿光影 / 器物不安感",
        "desc": "借潮湿、气味、旧木纹与民俗禁忌营造脊背发凉的真实诡异氛围。",
        "directive": "文风采用志怪幽微民俗流：从极其真实的日常器物与节令禁忌切入，用不协调的小细节渐次渗出不安感，绝不廉价跳吓。",
    },
    # 现代与深度
    {
        "id": "restrained_realist",
        "name": "冷峻冰山白描",
        "category": "现代与深度",
        "reference_flavor": "海明威 / 卡佛克制留白",
        "desc": "短句精准、动词有力，情绪压在动作、器物与静默下，拒绝直白抒情。",
        "directive": "文风采用冷峻冰山白描：多短句、零废话修饰，环境细节如刀锋般点出，情绪藏在未说完的话与微动作背后。",
    },
    {
        "id": "psychological_polyphony",
        "name": "俄式心理复调深潜",
        "category": "现代与深度",
        "reference_flavor": "陀氏 / 张爱玲式折返",
        "desc": "细密捕捉人物犹疑、误判与潜台词暗流，善用光影意象折射道德撕裂。",
        "directive": "文风采用俄式心理复调：紧扣聚焦视角的心思折返、记忆联想与道德拉扯，环境投射心境，对话克制却句句藏锋。",
    },
    {
        "id": "lyrical_atmosphere",
        "name": "抒情风物与散文流",
        "category": "现代与深度",
        "reference_flavor": "汪曾祺 / 四季烟火",
        "desc": "舒缓从容，擅长描写四季光影、风味饮食、植物肌理与小人物的温柔韧劲。",
        "directive": "文风采用抒情风物流：节奏温厚舒展，充分展开光影气候、饮食气味、街巷声响等生活美学细节，于平淡处见深情。",
    },
    # 影视与强节奏
    {
        "id": "cinematic_lens",
        "name": "电影广角与镜头调度",
        "category": "影视与强节奏",
        "reference_flavor": "空间景深 / 声音先行",
        "desc": "广角定场、中景推进、微距特写交替切换，段落剪辑感极强，利好漫剧改编。",
        "directive": "文风采用电影广角镜头感：每场先建立空间纵深、光线色温与环境声音，再切人物肢体与关键器物特写，转场干净利落。",
    },
    {
        "id": "noir_detective",
        "name": "冷硬派黑色悬疑",
        "category": "影视与强节奏",
        "reference_flavor": "雨夜烟雾 / 线索嵌景",
        "desc": "高反差阴影、烟雾潮气与冷幽默旁白，把物理线索不动声色埋进环境描写。",
        "directive": "文风采用冷硬派黑色悬疑：环境压抑具质感，明暗对比强烈，将物证与异常声响自然嵌入日常景物之中。",
    },
    {
        "id": "punchy_serial",
        "name": "强钩子高密度连载",
        "category": "影视与强节奏",
        "reference_flavor": "紧凑爽感 / 章尾卡点",
        "desc": "段落轻快、信息密度高，开篇直入异常现场，每 300 字一次局势微转折，结尾强悬念。",
        "directive": "文风采用强钩子连载节奏：开篇立刻抛异常细节与危机，环境与器物描写服务于悬念推进，章尾必须卡在反转或新疑问上。",
    },
]


def get_prose_style(style_id: str) -> dict[str, str]:
    for st in PROSE_STYLE_PRESETS:
        if st["id"] == style_id:
            return st
    return PROSE_STYLE_PRESETS[0]


def get_school(school_id: str) -> dict[str, Any]:
    for school in LITERARY_SCHOOLS:
        if school["id"] == school_id:
            return school
    return LITERARY_SCHOOLS[0]


def get_visual_style(style_id: str) -> dict[str, str]:
    for style in VISUAL_STYLE_PRESETS:
        if style["id"] == style_id:
            return style
    return VISUAL_STYLE_PRESETS[0]
