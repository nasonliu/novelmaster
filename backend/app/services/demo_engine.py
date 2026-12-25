"""High-craft, topic-aware Demo Engine for zero-key end-to-end studio exploration."""

from __future__ import annotations

import uuid
from typing import Any


def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _extract_theme(seed: str) -> str:
    s = (seed or "").strip()
    if not s:
        return "晚明漕运暗案"
    return s[:22].rstrip("，。；！？,.;!? ")


def _detect_genre(seed: str) -> str:
    s = seed or ""
    if any(k in s for k in ("193", "电报", "民国", "上海", "租界", "摩斯")):
        return "republican"
    if any(k in s for k in ("未来", "港城", "典当", "记忆", "赛博", "AI", "怀表")):
        return "scifi"
    if any(k in s for k in ("木匠", "榫卯", "木塔", "志怪", "妖", "鬼", "荒山")):
        return "folklore"
    return "ming"


def run_demo_task(task_name: str, ctx: dict[str, Any]) -> Any:
    handlers = {
        "step1_brainstorm": _step1_brainstorm,
        "step1_fuse": _step1_fuse,
        "step2_structure": _step2_structure,
        "step3_world": _step3_world,
        "step3_research": _step3_research,
        "step4_characters": _step4_characters,
        "step4_tune": _step4_tune,
        "step5_plot": _step5_plot,
        "step5_worldline_expand": _step5_worldline_expand,
        "step6_theater_batch": _step6_theater_batch,
        "step6_complications": _step6_complications,
        "step6_reaction": _step6_reaction,
        "step7_deliverables": _step7_deliverables,
        "step7_novel_part1": _step7_novel_part1,
        "step7_novel_part2": _step7_novel_part2,
        "step7_novel_part3": _step7_novel_part3,
        "step7_novel_expand": _step7_novel_expand,
        "step7_critics": _step7_critics,
        "step7_patch": _step7_patch,
        "step7_continuity_extract": _step7_continuity_extract,
        "step7_style_analyze": _step7_style_analyze,
        "step7_selection_rewrite": _step7_selection_rewrite,
        "step7_anti_slop_clean": _step7_anti_slop_clean,
    }
    fn = handlers.get(task_name)
    if not fn:
        raise ValueError(f"Unknown demo task: {task_name}")
    return fn(ctx)


def _step1_brainstorm(ctx: dict[str, Any]) -> dict[str, Any]:
    seed = ctx.get("seed_idea", "").strip()
    school = ctx.get("literary_school_id", "mckee_cinema")
    theme = _extract_theme(seed)
    genre = _detect_genre(seed)

    if genre == "republican":
        options = [
            {
                "id": "opt_1",
                "title": "寒雨电码",
                "logline": "1936 年冬雨的上海电报局，白班译电员林知夏发现夜班修线工顾沉在一份旧电文里偷偷改写了三处点划——两人从未谋面，却被迫共用一条加密线路抢救同一批被围困的学生。",
                "core_conflict": "职业纪律与救人本能正面冲撞；若互相暴露身份，两人都将落入租界探长圈套。",
                "moral_dilemma": "伪造一份足以致无辜巡捕丧命的假电文，还是眼看线人被夜审处决？",
                "protagonist_hook": "能凭发报机按键回弹的轻重分辨发报人手指创伤的译电天才。",
                "visual_selling_point": "霓虹雨夜玻璃电报房、黄铜发报键特写、纸带红墨批注与双时空叠化。",
                "genre_tags": ["双线悬疑", "民国谍影", "克制情愫"],
                "theory_notes": f"适配流派[{school}]：强化麦基期望鸿沟与认识论信息雾。",
            },
            {
                "id": "opt_2",
                "title": "静默十三秒",
                "logline": "电报中断的十三秒真空期里，一封本该发往南京的密电被掉包。白班与夜班各自以为对方才是内鬼，在逐字拆解摩斯节奏时才发现真正监听者就坐在机房玻璃墙外。",
                "core_conflict": "信息残缺下的双盲相互怀疑。",
                "moral_dilemma": "揭露真相保全清白，却会毁掉整条撤离暗线。",
                "protagonist_hook": "患有轻微耳鸣却能捕捉线路电流嗡鸣频率差的孤独修线工。",
                "visual_selling_point": "黑漆木机柜与冷蓝雨幕倒影、十三秒钟摆慢镜头。",
                "genre_tags": ["密室推理", "复调心理", "强反转"],
                "theory_notes": "遵循希区柯克悬念律与罗生门式双重视角。",
            },
            {
                "id": "opt_3",
                "title": "纸带灰烬",
                "logline": "围绕「" + theme + "」，一条被刻意烧掉一半的打孔纸带引发二十年前旧案回响。当白班女译电员拼出完整摩斯句式时，她意识到发报人竟然是已登记殉职的父亲。",
                "core_conflict": "当下撤离行动与家族隐秘历史的双重绞杀。",
                "moral_dilemma": "烧掉足以让父亲身败名裂的原稿，还是将其送交报馆公诸于世？",
                "protagonist_hook": "习惯用左手指尖摸纸带边缘毛刺判断年份的考据狂。",
                "visual_selling_point": "炉火灰烬中浮现微光孔洞、民国油墨报样蒙太奇。",
                "genre_tags": ["双时空", "家族秘辛", "冰山写实"],
                "theory_notes": "借东方草蛇灰线与热奈特插叙回溯。",
            },
            {
                "id": "opt_4",
                "title": "无名回电",
                "logline": "以「" + theme + "」为切口，电报局深夜反复收到来自废弃水塔频率的空白回电。两人借故障工单暗通消息，却在最终交汇之夜各自携带了彼此并不知晓的逮捕令。",
                "core_conflict": "双向奔赴的试探与身份对立。",
                "moral_dilemma": "执行任务留住自身筹码，还是在最后三秒按出警告暗码？",
                "protagonist_hook": "看似怯懦、实则记住全城四百条暗线走向的冷面学徒。",
                "visual_selling_point": "高耸雾夜铁塔剪影、孤灯电键与雨水砸碎玻璃的定格。",
                "genre_tags": ["高密度钩子", "身份错位", "漫剧爆款"],
                "theory_notes": "采用漫剧 3 秒强钩子与价值电荷持续翻转。",
            },
        ]
    else:
        options = [
            {
                "id": "opt_1",
                "title": "封河验银录",
                "logline": f"围绕「{theme}」，能靠敲击声辨出青瓷暗裂与劣银成色的落第账房沈砚，在封河前夜奉命复核沉没的漕粮银船。当他在舱底淤泥里听出空心银锭时，却看见押运旧友裴照袖口沾着不该存在的西域朱砂。",
                "core_conflict": "铁证指向至交旧友，而上司督粮官限三更前签字封账——若不签，沈砚全家连坐；若签字，下游三县冬赈彻底化为乌有。",
                "moral_dilemma": "保全旧友与自身性命，还是撕破整条漕运黑链引发滔天震荡？",
                "protagonist_hook": "指腹生满铜钱老茧、听觉敏锐却最怕亏欠人情的落魄算学奇才。",
                "visual_selling_point": "冰雨码头烛火摇曳、铜锤叩击官银震起细雪、青瓷裂纹微距与朱砂红袖。",
                "genre_tags": ["历史考据", "双线悬疑", "权谋暗战"],
                "theory_notes": f"适配流派[{school}]：强调价值电荷翻转与冰山感官切片。",
            },
            {
                "id": "opt_2",
                "title": "冰下七万两",
                "logline": f"借「{theme}」为火种，沉船并非意外，而是一场精密计算水位与冰期的双重调包。主角每掀开一层账册，就发现真账与假账分别写在不同当事人的记忆和谎言里。",
                "core_conflict": "多方势力的罗生门证词与倒计时封河危机。",
                "moral_dilemma": "揭发所有人的谎言让赈银落空，还是利用一个更大的假账来救人？",
                "protagonist_hook": "精通水文刻漏与暗记算盘、表面唯唯诺诺的冷面核算师。",
                "visual_selling_point": "冷青冰面透出沉船灯影、算盘珠雨点般坠落的俯拍分镜。",
                "genre_tags": ["罗生门", "硬核推理", "考据写实"],
                "theory_notes": "强化认识论信息雾与公平线索投放。",
            },
            {
                "id": "opt_3",
                "title": "朱砂裂纹",
                "logline": f"从「{theme}」切入，一只被刻意留给主角的残破官窑 tea-bowl（青瓷盖碗）成了跨十年的无声密信。旧友的沉默究竟是背叛，还是替十年前那场冤案偿还旧债？",
                "core_conflict": "师徒恩义、旧日创伤与当下生存的道德撕裂。",
                "moral_dilemma": "逼旧友亲口认罪以求公道，还是替他背下黑锅护住最后一个证人？",
                "protagonist_hook": "随身携带一只绝不肯丢弃的裂口粗瓷盏，以裂痕丈量人心。",
                "visual_selling_point": "劣炭呛烟与朱砂印泥的特写对冲，暗调水墨工笔留白。",
                "genre_tags": ["东方草蛇灰线", "复调心理", "羁绊反转"],
                "theory_notes": "遵循脂砚斋评点法与斯坦尼潜台词双轨表演。",
            },
            {
                "id": "opt_4",
                "title": "三更漕鼓",
                "logline": f"紧扣「{theme}」，开篇即是沉船起吊、血色封条碎裂的生死高潮。倒叙回六时辰前，主角如何在码头暗市、茶肆暗语与衙门酷吏的三重夹击下逆转局势。",
                "core_conflict": "极致时间压缩与高频反转，每场戏结尾皆抛更大悬念。",
                "moral_dilemma": "在三更鼓绝前亲手烧毁唯一物证换取一线生机，还是孤注一掷敲响登闻鼓？",
                "protagonist_hook": "被迫从账房幕后走入风雪刀锋、靠嘴皮与耳力博弈的智谋者。",
                "visual_selling_point": "三更铜鼓震落冰霜、火把照亮河面浮冰的 3 秒强视觉开场。",
                "genre_tags": ["倒叙开篇", "漫剧强节奏", "高燃智斗"],
                "theory_notes": "融合漫剧 3 秒视觉钩子与麦基两难危机。",
            },
        ]

    return {"options": options}


def _step1_fuse(ctx: dict[str, Any]) -> dict[str, Any]:
    opt_a = ctx.get("option_a", {})
    opt_b = ctx.get("option_b", {})
    note = (ctx.get("user_note") or "").strip()
    title = f"{opt_a.get('title', '暗潮')[:2]}{opt_b.get('title', '裂痕')[-2:]}"
    return {
        "option": {
            "id": _uid("opt_fuse"),
            "title": title,
            "logline": (
                f"{opt_a.get('logline', '')} 同时融入另一条关键脉络："
                f"{opt_b.get('core_conflict', '')}"
                + (f"（创作融合指令：{note}）" if note else "")
            ),
            "core_conflict": f"{opt_a.get('core_conflict', '')} 并叠加：{opt_b.get('moral_dilemma', '')}",
            "moral_dilemma": opt_a.get("moral_dilemma") or opt_b.get("moral_dilemma", ""),
            "protagonist_hook": f"{opt_a.get('protagonist_hook', '')}；同时保留「{opt_b.get('protagonist_hook', '')}」的性格锋芒。",
            "visual_selling_point": f"{opt_a.get('visual_selling_point', '')} + {opt_b.get('visual_selling_point', '')}",
            "genre_tags": list(dict.fromkeys((opt_a.get("genre_tags") or [])[:2] + (opt_b.get("genre_tags") or [])[:2] + ["融合企划"])),
            "theory_notes": "融合两张提案的强冲突骨架与冰山细节优势。",
        }
    }


def _step2_structure(ctx: dict[str, Any]) -> dict[str, Any]:
    cfg = ctx.get("narrative_config", {})
    timelines: list[str] = cfg.get("timeline_modes") or ["in_medias_res", "dual_strand"]
    pov_mode = cfg.get("pov_mode", "multi_pov")
    title = (ctx.get("selected_logline") or {}).get("title", "封河验银录")
    genre = _detect_genre(ctx.get("seed_idea", ""))

    if genre == "republican":
        base_fabula = [
            ("fab_1", 1, "七日前 · 暗夜", "B线", "十秒断电与旧码泄露", "城西秘密电台暴露，顾沉在修线箱底发现半张被撕碎的加密表。", ["顾沉", "周探长"], "内部暗号被截取"),
            ("fab_2", 2, "当夜 20:00", "A线", "白班留下的红墨改痕", "林知夏接班前核对旧纸带，敏锐察觉三处点划被人用极轻力道篡改。", ["林知夏"], "发现异常摩尔斯节奏"),
            ("fab_3", 3, "当夜 22:30", "B线", "机房窗外的监听靴声", "顾沉冒雨爬上电杆检修，确认对面洋楼亮起监听灯，而巡捕房车已封锁巷口。", ["顾沉", "周探长"], "封锁线提前收缩"),
            ("fab_4", 4, "次日 01:00", "A线", "玻璃隔断的双盲交锋", "两人在交接窗短暂碰面，各自怀着误判试探对方底细，茶杯雾气遮住手势。", ["林知夏", "顾沉"], "身份互相起疑"),
            ("fab_5", 5, "次日 03:15", "A/B合流", "伪造电文的道德两难", "真令要求即刻出卖线人；林知夏必须在伪造假电与暴露自己之间二选一。", ["林知夏", "顾沉", "周探长"], "倒计时最后十分钟"),
            ("fab_6", 6, "黎明 05:30", "尾声", "雨停后的空白回电", "撤离信号成功发往江面，却只剩一只被压住的铜钥匙留在交接桌上。", ["林知夏", "周探长"], "结局留白与余震"),
        ]
    else:
        base_fabula = [
            ("fab_1", 1, "三日前 · 暗线", "B线", "官窑验印与朱砂易主", "裴照在驿馆暗中接下一盒西域朱砂与半枚残缺勘合符，神色凝重。", ["裴照", "严督粮"], "密令提前下达"),
            ("fab_2", 2, "封河前夜 戌时", "A线", "沈砚受命验看沉船账", "严督粮召落第账房沈砚登船复核，口头催促签字封账，实则暗藏试探。", ["沈砚", "严督粮"], "督粮官限三更封账"),
            ("fab_3", 3, "封河前夜 亥时初", "A线", "舱底叩银听出空心声", "沈砚冒寒潜入底舱，以铜锤敲击湿银，惊觉其中三分之一竟是铅芯空壳。", ["沈砚"], "听觉专长触发鸿沟"),
            ("fab_4", 4, "封河前夜 亥时末", "A/B合流", "茶肆压盖与错位试探", "劣炭呛烟的渡口茶肆里，沈砚与旧友裴照重逢；一枚杯盖暗号却引出致命误判。", ["沈砚", "裴照"], "发现袖口朱砂"),
            ("fab_5", 5, "封河前夜 子时", "B线", "督粮官反扑与两难死局", "严督粮封锁码头，逼沈砚当场指出真账藏处或替罪画押，旧友被押上浮桥。", ["沈砚", "裴照", "严督粮"], "危机逼近极点"),
            ("fab_6", 6, "五更 · 河冰微裂", "尾声", "裂盏留证与逆风放舟", "沈砚借裂口青瓷盏反将严督粮一军，赈银暗度封河线，而旧友转身走入浓雾。", ["沈砚", "裴照"], "价值翻转完成"),
        ]

    fabula_events = [
        {
            "id": fid,
            "chrono_order": order,
            "time_label": tlabel,
            "strand": strand,
            "title": ev_title,
            "summary": summary,
            "key_characters": chars,
            "causal_trigger": trigger,
        }
        for fid, order, tlabel, strand, ev_title, summary, chars, trigger in base_fabula
    ]

    # Build Discourse order reflecting user's selected timeline_modes!
    if "in_medias_res" in timelines:
        order_ids = ["fab_5", "fab_2", "fab_1", "fab_3", "fab_4", "fab_6"]
        devices = {
            "fab_5": "开篇倒叙强钩子",
            "fab_2": "回切六时辰前 · 正叙",
            "fab_1": "双线暗流插叙",
            "fab_3": "正叙递进",
            "fab_4": "慢镜头潜台词交锋",
            "fab_6": "环形闭环收束" if "circular" in timelines else "高潮后余韵收束",
        }
    elif "intercalated_flashbacks" in timelines:
        order_ids = ["fab_2", "fab_3", "fab_1", "fab_4", "fab_5", "fab_6"]
        devices = {
            "fab_2": "正叙起势",
            "fab_3": "现场异变触发悬念",
            "fab_1": "碎片化插叙（旧因回闪）",
            "fab_4": "当下慢镜头博弈",
            "fab_5": "危机顶点",
            "fab_6": "尾声留白",
        }
    elif "dual_strand" in timelines:
        order_ids = ["fab_2", "fab_1", "fab_3", "fab_4", "fab_5", "fab_6"]
        devices = {
            "fab_2": "A线开场",
            "fab_1": "B线平行切入",
            "fab_3": "A线调查升级",
            "fab_4": "A/B双线交汇",
            "fab_5": "双线合拢引爆",
            "fab_6": "余韵收束",
        }
    else:
        order_ids = ["fab_1", "fab_2", "fab_3", "fab_4", "fab_5", "fab_6"]
        devices = {f"fab_{i}": "顺叙递进" for i in range(1, 7)}

    if "circular" in timelines and "fab_6" in devices:
        devices["fab_6"] = "首尾环形镜像闭环"

    fab_map = {e["id"]: e for e in fabula_events}
    pov_cycle = ["沈砚", "裴照", "严督粮"] if genre != "republican" else ["林知夏", "顾沉", "周探长"]
    discourse_units = []
    for idx, fid in enumerate(order_ids, start=1):
        ev = fab_map[fid]
        if pov_mode == "single_limited":
            pov_name = pov_cycle[0]
        elif pov_mode == "multi_pov":
            pov_name = ev["key_characters"][0] if ev["key_characters"] else pov_cycle[(idx - 1) % len(pov_cycle)]
        elif pov_mode == "rashomon_unreliable":
            pov_name = pov_cycle[(idx - 1) % len(pov_cycle)]
        else:
            pov_name = "节制全知叙述者"

        dur = "scene"
        if idx == 1 and "in_medias_res" in timelines:
            dur = "pause"
        elif idx == 3 and "intercalated_flashbacks" in timelines:
            dur = "summary"
        elif idx == 4:
            dur = "scene"

        discourse_units.append(
            {
                "id": f"disc_{idx}",
                "discourse_order": idx,
                "fabula_event_id": fid,
                "label": f"第 {idx} 场 · {ev['title']}",
                "narrative_device": devices[fid],
                "pov_character_name": pov_name,
                "duration_mode": dur,
                "rationale": f"在《{title}》中用「{devices[fid]}」处理{ev['time_label']}，通过视角「{pov_name}」拉开信息差。",
            }
        )

    return {"fabula_events": fabula_events, "discourse_units": discourse_units}


def _step3_world(ctx: dict[str, Any]) -> dict[str, Any]:
    style = ctx.get("visual_style_lock", {})
    style_zh = style.get("style_prompt_zh", "新国风电影厚涂")
    style_en = style.get("style_prompt_en", "Chinese cinematic painterly impasto")
    neg = style.get("negative_prompt", "lowres, blurry, watermark")
    genre = _detect_genre(ctx.get("seed_idea", ""))

    if genre == "republican":
        rules = [
            {
                "id": "wr_1",
                "domain": "通信制度",
                "title": "电报底纸双人核签制",
                "rule_statement": "任何发往城外的电报必须在打孔纸带旁留存值班双签与发报机编号。",
                "social_consequence": "改写一处点划就意味着会连累交班搭档共同受审，逼出隐蔽的暗语博弈。",
                "iceberg_hidden_layer": "三年前曾发生过一起未公开的伪电泄密案，催生了这套高压制度。",
            },
            {
                "id": "wr_2",
                "domain": "环境与物理",
                "title": "冬雨夜潮湿漏电与信号串扰",
                "rule_statement": "湿冷梅雨或冬雨会让裸露铜线产生微弱嗡鸣与窜音。",
                "social_consequence": "老修线工能听声定位窃听支线，成为反监控的隐秘利器。",
                "iceberg_hidden_layer": "只有老技师才懂用蜡布缠接避开巡捕房监听。",
            },
        ]
        scene_assets = [
            {
                "id": "loc_1",
                "name": "租界电报局夜班机房",
                "era_and_location": "1936 年冬夜 · 上海公共租界",
                "scene_description": "高挑玻璃隔断分隔白班与夜班区，深绿罩台灯投下狭长冷暖对比光束，湿漉漉的雨痕滑过铁框窗格，桌面散落打孔纸带与黄铜发报键。",
                "lighting_mood": "冷蓝雨幕外景 + 局部琥珀台灯体积光",
                "researched_details": ["老式摩斯铜电键", "打孔纸带卷盘", "绿玻璃银行家台灯"],
                "concept_prompt_zh": f"{style_zh}，1936 年冬夜上海电报局内部空镜，铁框高窗外冷雨霓虹模糊，深绿玻璃台灯照亮桌面黄铜电报键与纸带卷盘，潮湿空气微尘颗粒，广角电影概念设计图",
                "concept_prompt_en": f"{style_en}, 1936 winter rainy night Shanghai telegraph office interior establishing shot, tall steel-framed windows with wet rain streaks and muted neon reflection, vintage brass Morse telegraph key and perforated paper tape under green banker lamp, moody slate-blue ambient shadow, no people",
                "negative_prompt": neg + ", smartphone, modern computer, LED screen",
                "visual_anchor_en": "1936 rainy Shanghai telegraph office, steel-framed windows, green glass banker lamp, brass Morse key, perforated paper tape",
            },
            {
                "id": "loc_2",
                "name": "雨夜屋顶检修走廊",
                "era_and_location": "1936 年冬夜 · 电报局对面旧楼顶",
                "scene_description": "湿滑青瓦与交错铜电缆在风中微颤，远景可见租界钟楼微弱雾光，一盏提灯在积水中拉出晃动倒影。",
                "lighting_mood": "阴沉月光剪影 + 局部冷白手电束",
                "researched_details": ["瓷瓶绝缘子", "油布雨衣滴水", "老式铅皮电缆"],
                "concept_prompt_zh": f"{style_zh}，1936 年民国上海暴雨夜屋顶电缆与陶瓷绝缘子特写，远景雾锁钟楼，冷青阴影与微弱黄灯倒影，电影环境概念图",
                "concept_prompt_en": f"{style_en}, 1936 Shanghai rainy night rooftop telegraph cables and porcelain insulators, wet slate tiles reflecting distant foggy clocktower light, cinematic establishing wide shot, no people",
                "negative_prompt": neg + ", modern skyscraper, AC unit, satellite dish",
                "visual_anchor_en": "1936 wet rooftop telegraph cables, porcelain insulators, distant foggy clocktower",
            },
        ]
        prop_assets = [
            {
                "id": "prop_1",
                "name": "红墨批注打孔纸带",
                "narrative_function": "连接白班与夜班的隐秘信物",
                "prop_description": "泛黄窄纸带上整齐排布摩斯打孔，其中三处被细尖钢笔以暗红墨水微不可察地描边。",
                "concept_prompt_zh": f"{style_zh}，微距道具设定图，泛黄民国电报打孔纸带，局部三处孔洞有暗红钢笔墨水勾边，背景冷墨色木桌，电影级布光",
                "concept_prompt_en": f"{style_en}, macro prop design sheet of vintage 1936 perforated yellow telegraph paper tape with subtle crimson fountain pen ink markings around three holes, resting on dark aged oak desk, shallow depth of field",
                "negative_prompt": neg,
                "visual_anchor_en": "yellow perforated telegraph paper tape with crimson ink marks",
            }
        ]
    else:
        rules = [
            {
                "id": "wr_1",
                "domain": "漕运与财政制度",
                "title": "封河勘合与双人封条律",
                "rule_statement": "凡冬季封河前起运的官银，必由押运官与本地核算师双签勘合符，方得入库。",
                "social_consequence": "督粮官无法独吞亏空，必须威逼或诱骗落魄账房沈砚签字作保。",
                "iceberg_hidden_layer": "这套制度本是为防前代漕弊而设，如今却成了上下串联分赃的护身符。",
            },
            {
                "id": "wr_2",
                "domain": "工艺与物证",
                "title": "叩银听声与官窑釉裂密码",
                "rule_statement": "真官银敲击呈清越短颤音，掺铅空心银则闷钝发木；青瓷冰裂在受热茶气时显色各异。",
                "social_consequence": "沈砚的市井手艺在无形中打破权力封锁，也让每一次倒茶试探都暗藏杀机。",
                "iceberg_hidden_layer": "朱砂实为西域贡品，只流通于京城少数印局与私铸坊。",
            },
        ]
        scene_assets = [
            {
                "id": "loc_1",
                "name": "封河前夜渡口茶肆",
                "era_and_location": "晚明 · 运河码头边破旧茶肆",
                "scene_description": "低矮木梁熏满煤烟，门口挂着被江风掀动的厚蓝布棉帘。泥炭小炉烧着劣质黑炭，青烟淡淡浮动，案上置裂口粗青瓷盖碗与一把旧算盘，窗外隐约可见冰面浮灯与沉船桅杆。",
                "lighting_mood": "冷靛青河雾外光 + 炉火与油灯暗琥珀暖光",
                "researched_details": ["劣质黑炭青烟", "青瓷盖碗压杯盖暗号", "蓝布棉帘防寒", "晚明铁头算盘"],
                "concept_prompt_zh": f"{style_zh}，晚明运河渡口木构老茶肆室内环境概念图，门口掀起的蓝布棉帘漏进冷蓝河雾与冰面灯光，泥炭火炉飘起细微呛烟，粗木茶桌上摆着青瓷盖碗与旧算盘，强明暗体积光，无人空镜",
                "concept_prompt_en": f"{style_en}, late Ming dynasty riverside tea house interior establishing shot, weathered timber beams stained with soot, thick indigo cotton door curtain parting to reveal cold foggy frozen canal lights outside, small clay brazier emitting thin charcoal smoke, celadon lidded teacup and worn wooden abacus on rough table, chiaroscuro volumetric lighting, no people",
                "negative_prompt": neg + ", plastic chair, electric bulb, modern thermos, bright neon",
                "visual_anchor_en": "late Ming riverside tea house, soot-darkened beams, indigo cotton curtain, clay charcoal brazier, thin smoke, rough wood table",
            },
            {
                "id": "loc_2",
                "name": "结冰漕运沉船码头",
                "era_and_location": "晚明 · 运河三号码头",
                "scene_description": "粗麻缆绳斜拉住半浮冰面的沉船船舷，栈桥覆着薄霜，几盏纸灯笼在凛冽北风里剧烈摇晃，水岸堆满湿木银箱与撕破的红封条。",
                "lighting_mood": "冷墨月色全景 + 零星火把绛红焦点",
                "researched_details": ["麻绳绞盘", "湿木银箱", "明代官府朱笔封条"],
                "concept_prompt_zh": f"{style_zh}，晚明运河封河前夜沉船码头广角概念图，薄冰河面露出倾斜漕船桅杆，木栈桥结霜，湿木银箱贴着撕裂红封条，风中灯笼与冷雾火把，极具悬疑电影张力",
                "concept_prompt_en": f"{style_en}, late Ming frozen canal dock wide establishing shot at night, tilted half-sunken grain barge trapped in thin drifting ice, frosted timber pier, wet wooden silver chests with torn crimson paper seals, wind-tossed lanterns and distant torches cutting through cold blue mist, cinematic suspense atmosphere, no people",
                "negative_prompt": neg + ", steel ship, crane, concrete dock, modern lamppost",
                "visual_anchor_en": "late Ming frozen canal dock, half-sunken barge in thin ice, frosted timber pier, torn crimson paper seals",
            },
        ]
        prop_assets = [
            {
                "id": "prop_1",
                "name": "裂口官窑青瓷盖碗",
                "narrative_function": "草蛇灰线核心信物与压杯暗号载体",
                "prop_description": "碗沿有一道细微冰裂暗纹，遇热茶渗出极浅朱褐痕迹；碗盖轻压杯沿即代表‘隔墙有耳’。",
                "concept_prompt_zh": f"{style_zh}，道具概念设定图，晚明粗青瓷盖碗特写，碗沿一道精致冰裂暗纹隐现微红茶渍，冷墨色湿润木桌背景，体积侧光微距",
                "concept_prompt_en": f"{style_en}, macro prop design sheet of a late Ming cracked celadon lidded teacup, hairline ice-crackle flaw near the rim stained faintly reddish-brown, resting on dark damp wood surface, dramatic side rim lighting",
                "negative_prompt": neg,
                "visual_anchor_en": "cracked late Ming celadon lidded teacup with hairline flaw near rim",
            },
            {
                "id": "prop_2",
                "name": "西域朱砂印泥小盒",
                "narrative_function": "指向幕后真凶与旧友破绽的关键铁证",
                "prop_description": "巴掌大小的暗铜扁盒，开启后朱砂色泽沉郁泛紫，细腻油润，与寻常漕司劣质印泥截然不同。",
                "concept_prompt_zh": f"{style_zh}，微距道具概念图，古旧暗铜圆扁印泥盒微开，里面是深郁泛紫的西域朱砂印泥，旁边散落一点红色干粉，冷灰桌面对比",
                "concept_prompt_en": f"{style_en}, macro prop illustration of an antique dark bronze flat seal-paste box slightly open, deep purplish-crimson Western cinnabar ink paste inside, fine red dust smeared on cold slate-grey wood",
                "negative_prompt": neg,
                "visual_anchor_en": "antique dark bronze flat box holding deep crimson cinnabar ink paste",
            },
        ]

    return {
        "world_rules": rules,
        "scene_assets": scene_assets,
        "prop_assets": prop_assets,
    }


def _step3_research(ctx: dict[str, Any]) -> dict[str, Any]:
    realism = int(ctx.get("realism_dial", 3))
    topic = (ctx.get("topic") or "").strip()
    local_hits = ctx.get("local_hits") or []
    web_hits = ctx.get("web_hits") or []
    genre = _detect_genre(ctx.get("seed_idea", ""))

    # If user uploaded local docs or searched a custom topic, fold snippet right into facts!
    extra_facts = []
    for hit in (local_hits + web_hits)[:3]:
        snippet = (hit.get("snippet") or hit.get("content") or "").strip()
        if snippet:
            extra_facts.append(
                {
                    "fact": snippet[:120],
                    "source": hit.get("source") or hit.get("filename") or "外部检索资料",
                    "confidence": "high",
                }
            )

    if topic and extra_facts:
        return {
            "dossiers": [
                {
                    "id": _uid("dos"),
                    "topic": topic,
                    "category": "专项补充考据",
                    "gap_question": f"如何在不掉书袋的前提下把「{topic}」自然织入人物动作与场景？",
                    "verified_facts": extra_facts,
                    "anachronism_guards": [
                        f"禁止让角色直接背诵「{topic}」的百科定义或现代术语。",
                        "器物与工序成本须符合当时社会阶层，避免无代价炫技。",
                    ],
                    "transmutation_options": [
                        {
                            "id": "opt_hard",
                            "label": "硬核考据版",
                            "realism_level": 5,
                            "description": "严格忠于资料原貌，只留白不改制，标注演绎边界。",
                            "adaptation_technique": "史料直采 + 冰山留白",
                            "canonical_result": f"全书严格按原始资料逻辑执行「{topic}」，禁止超前技术。",
                        },
                        {
                            "id": "opt_drama",
                            "label": "戏剧写实版（推荐）",
                            "realism_level": 3,
                            "description": "保留真实触感与核心机制，适度压缩耗时与流程以拉高节奏。",
                            "adaptation_technique": "戏剧压缩 + 动作外化",
                            "canonical_result": f"「{topic}」保留真实质感与禁忌，时间与门槛按剧情张力适度收紧。",
                        },
                        {
                            "id": "opt_myth",
                            "label": "架空演绎版",
                            "realism_level": 2,
                            "description": "抽取真实逻辑神韵，与世界观悬疑规则嫁接放大。",
                            "adaptation_technique": "借壳转译 + 规则外推",
                            "canonical_result": f"将「{topic}」演绎为本世界特有的行业暗号与核心谜题机制。",
                        },
                    ],
                    "selected_option_id": "opt_drama" if realism == 3 else ("opt_hard" if realism >= 4 else "opt_myth"),
                    "locked_canon_note": f"已锁定「{topic}」演绎策略（保真度 {realism}/5）。",
                    "iceberg_sensory_slices": [
                        f"涉及「{topic}」时优先描摹温度、气味与指尖磨损痕迹。",
                        "将行规隐藏在一次突然停顿的眼神与未说完的半句话里。",
                    ],
                    "source_mode": "local+web" if local_hits and web_hits else ("local" if local_hits else "web"),
                }
            ]
        }

    if genre == "republican":
        dossiers = [
            {
                "id": "dos_1",
                "topic": "1930 年代摩斯打孔纸带与电报稽核流程",
                "category": "行业流程与器物",
                "gap_question": "白班与夜班未曾谋面，如何合法又隐蔽地在纸带上传递二次暗号？",
                "verified_facts": [
                    {"fact": "早期商用高速发报采用克利德打孔纸带机，纸带先经校对员验孔再过机发射。", "source": "近代电信史料", "confidence": "high"},
                    {"fact": "译电室通常以玻璃隔断隔离收发与管理区域，底纸需留档备查。", "source": "上海旧电信局志", "confidence": "medium"},
                ] + extra_facts[:1],
                "anachronism_guards": ["禁止出现‘路由器’‘数据包’‘防火墙’等现代计算机词汇", "禁止出现圆珠笔（1940s后普及）与塑料荧光笔"],
                "transmutation_options": [
                    {"id": "opt_hard", "label": "硬核档案版", "realism_level": 5, "description": "严格采用克利德机、钢笔红墨与双人底单核销程序。", "adaptation_technique": "原貌考据", "canonical_result": "译电错误必有工号追责，所有暗码必须藏在合理勘误痕内。"},
                    {"id": "opt_drama", "label": "戏剧写实版", "realism_level": 3, "description": "放大打孔节奏听觉辨识度，压缩繁琐转接步骤，聚焦十三秒停顿。", "adaptation_technique": "听觉压缩放大", "canonical_result": "主角可通过电键回弹声识别不同发报人手癖，成为剧情悬疑核心。"},
                    {"id": "opt_myth", "label": "暗黑意象版", "realism_level": 2, "description": "将纸带孔洞与雨夜窗格投影视觉化，强化漫剧象征构图。", "adaptation_technique": "视觉母题转译", "canonical_result": "纸带孔洞成为全剧双线剪辑的转场图形锚点。"},
                ],
                "selected_option_id": "opt_drama",
                "locked_canon_note": "已锁定戏剧写实版：允许主角凭回弹声识别发报人手癖。",
                "iceberg_sensory_slices": [
                    "微酸潮湿的黄纸带卷味混合着发报机铜轴的机油气。",
                    "雨水砸上铁窗的碎响掩盖了第三声刻意压轻的顿点。",
                ],
                "source_mode": "demo",
            },
            {
                "id": "dos_2",
                "topic": "上海冬夜公共租界巡捕房夜查与宵禁习惯",
                "category": "社会制度与空间",
                "gap_question": "巡捕房听见风声后能有多快封锁机房，留给主角的物理窗口有多少？",
                "verified_facts": [
                    {"fact": "夜间巡捕房依靠警笛接力与电话转接布控，从报案到封巷通常需 8–15 分钟。", "source": "民国市政警务档案", "confidence": "medium"},
                    {"fact": "租界内电报局涉外电文须经特定督察签核，形成天然官僚缝隙。", "source": "近代报业通信史", "confidence": "medium"},
                ],
                "anachronism_guards": ["禁止出现‘监控摄像头’‘卫星定位’‘热成像’", "禁止把巡捕与现代公安职级混用"],
                "transmutation_options": [
                    {"id": "opt_hard", "label": "硬核警务版", "realism_level": 5, "description": "精确卡死 12 分钟封锁窗口与华捕/洋探长权限冲突。", "adaptation_technique": "时间锁死", "canonical_result": "每场夜戏必须在物理时间约束内完成取证或撤离。"},
                    {"id": "opt_drama", "label": "紧张倒计时版", "realism_level": 3, "description": "用楼下哨声、皮靴声与钟表滴答压缩心理压迫感。", "adaptation_technique": "声效倒计时", "canonical_result": "每次对白轮次都伴随着探长皮靴逼近一层楼梯。"},
                    {"id": "opt_myth", "label": "黑色电影版", "realism_level": 2, "description": "将租界雨雾夸大为半封闭迷宫舞台，强化宿命感。", "adaptation_technique": "气氛浓缩", "canonical_result": "机房成为孤岛，唯一出口是对面屋顶的雨中电缆。"},
                ],
                "selected_option_id": "opt_drama",
                "locked_canon_note": "已锁定紧张倒计时版：以哨声与皮靴步频推动压迫。",
                "iceberg_sensory_slices": [
                    "楼道冷风里突然飘进湿呢子大衣与劣质烟草的气味。",
                    "玻璃隔断映出探长帽檐滴落在地板上的三点水迹。",
                ],
                "source_mode": "demo",
            },
        ]
    else:
        dossiers = [
            {
                "id": "dos_1",
                "topic": "晚明冬季茶肆取暖、劣炭与市井暗语",
                "category": "饮食起居与礼制",
                "gap_question": "封河前夜的码头茶肆靠什么取暖与照明？有哪些细节能立刻建立时代真实感？",
                "verified_facts": [
                    {"fact": "明代平民冬日茶肆多用泥炭炉烧杂炭或黑炭，烟气呛鼻且需挂厚棉帘挡风。", "source": "《天工开物》与明清笔记整理", "confidence": "high"},
                    {"fact": "老茶客与码头帮派常以杯盖斜压、提壶朝向作为警示‘隔墙有耳’的无声暗号。", "source": "漕帮民俗考辨", "confidence": "inferred"},
                ] + extra_facts[:1],
                "anachronism_guards": ["严禁出现现代审讯词汇如‘心理博弈’‘底牌’‘套话逻辑’", "明代普通茶肆不可遍地摆放高档玻璃镜或白炽亮光"],
                "transmutation_options": [
                    {"id": "opt_hard", "label": "硬核考据版", "realism_level": 5, "description": "严守晚明器物成本，穷酸茶肆仅点小油灯，劣炭味贯穿对话。", "adaptation_technique": "巴特真实效果", "canonical_result": "全书夜间室内戏均受昏暗照明约束，人物靠凑近听声辨色。"},
                    {"id": "opt_drama", "label": "戏剧写实版（推荐）", "realism_level": 3, "description": "保留劣炭呛烟与压杯盖暗号，适度放大火光在面部形成的电影级对比。", "adaptation_technique": "戏剧压缩 + 光影放大", "canonical_result": "压杯盖暗号升格为全书草蛇灰线：每一次压盖都暗示关系裂变。"},
                    {"id": "opt_myth", "label": "写意悬疑版", "realism_level": 2, "description": "将炭烟与冰雾抽离成山水留白意象，着重烘托心理压迫。", "adaptation_technique": "美学意象化", "canonical_result": "浓烟转暗与炉火爆星固定用作撒谎瞬间的视觉母题。"},
                ],
                "selected_option_id": "opt_drama",
                "locked_canon_note": "已锁定戏剧写实版：压杯盖暗号正式写入世界观伏笔表。",
                "iceberg_sensory_slices": [
                    "劣质黑炭噼啪炸出一粒火星，带起一阵刺喉的苦烟味。",
                    "指尖蘸了残茶无声按住青瓷杯盖边缘，发出极轻的瓷响。",
                    "厚蓝布棉帘被江风掀开一角，冰茬子混着铁锈腥气扑进屋来。",
                ],
                "source_mode": "demo",
            },
            {
                "id": "dos_2",
                "topic": "明代官银成色检验与掺铅作伪手法",
                "category": "行业流程与器物",
                "gap_question": "主角如何在不开炉熔银的前提下快速察觉沉船银锭被掉包？",
                "verified_facts": [
                    {"fact": "足色纹银以硬物轻敲声音清脆短暂，灌铅或挖空嵌铜者声音发闷且坠手感失常。", "source": "明代货币史考证", "confidence": "high"},
                    {"fact": "地方银锭必打铸造银匠与府县戳记，旧银边角磨损可辨出流通轨迹。", "source": "中国古代银锭铭文资料", "confidence": "high"},
                ],
                "anachronism_guards": ["严禁使用‘光谱分析’‘密度仪’‘百分比含铅量’", "避免让账房长篇大论科普冶金流程"],
                "transmutation_options": [
                    {"id": "opt_hard", "label": "硬核鉴银版", "realism_level": 5, "description": "坚持结合叩声、看蜂窝气孔与称重三步检验，杜绝玄学一眼定论。", "adaptation_technique": "多证互校", "canonical_result": "沈砚必须借机刮取一小片银屑才敢下断语。"},
                    {"id": "opt_drama", "label": "戏剧写实版（推荐）", "realism_level": 3, "description": "保留叩声发闷与看戳记逻辑，把多年苦练压缩成指节轻叩的一瞬停顿。", "adaptation_technique": "冰山技能外化", "canonical_result": "铜锤叩银声成为全剧标志性听觉钩子与分镜音效。"},
                    {"id": "opt_myth", "label": "传奇技艺版", "realism_level": 2, "description": "适度强化听觉传奇性，让他连三尺水下银箱也能听出虚实。", "adaptation_technique": "适度夸饰演绎", "canonical_result": "主角获得近乎奇闻的‘听银辩伪’标签，增强漫剧爽感。"},
                ],
                "selected_option_id": "opt_drama",
                "locked_canon_note": "已锁定戏剧写实版：叩银发闷需与戳记磨损互相印证。",
                "iceberg_sensory_slices": [
                    "铜锤尾轻叩湿漉漉的银锭，声音没有余颤，像砸在一块湿泥砖上。",
                    "沈砚拇指指腹摩挲着银底戳记毛刺，那里残留着一星极细的青灰铅屑。",
                ],
                "source_mode": "demo",
            },
            {
                "id": "dos_3",
                "topic": "西域朱砂印泥与晚明漕司封条规制",
                "category": "物证与服饰",
                "gap_question": "为什么袖口沾的一点朱砂能瞬间坐实旧友卷入高层密谋？",
                "verified_facts": [
                    {"fact": "寻常县衙封条用土朱或赭石调糊，干后偏砖红且易掉粉；高品朱砂油泥色泽深紫红、久不褪色。", "source": "古法颜料与印泥工艺录", "confidence": "high"},
                    {"fact": "冬日棉袍袖口沾上油性印泥极难搓净，仅留一层暗淡晕影。", "source": "生活细节常识", "confidence": "medium"},
                ],
                "anachronism_guards": ["不可把印泥写成‘化学荧光剂’或‘油漆稀释’", "不可出现现代拉链、魔术贴或化纤袖口"],
                "transmutation_options": [
                    {"id": "opt_hard", "label": "硬核辨色版", "realism_level": 5, "description": "必须凑近油灯火光借反光与油脂味才能区分普通土朱与西域朱砂。", "adaptation_technique": "物理条件制约", "canonical_result": "必须等人物举杯凑近炭火的一瞬，主角才真正看清袖口朱砂。"},
                    {"id": "opt_drama", "label": "戏剧写实版（推荐）", "realism_level": 3, "description": "炭火一亮一暗间袖口紫红微光骤现，形成极具张力的电影微距揭示。", "adaptation_technique": "视觉特写爆发", "canonical_result": "成为茶肆试探戏中导演投喂私密线索与分镜特写的核心锚点。"},
                    {"id": "opt_myth", "label": "象征美学版", "realism_level": 2, "description": "将朱砂视为罪孽烙印的视觉隐喻，全片仅在关键背叛场次使用正红。", "adaptation_technique": "色彩符号控制", "canonical_result": "全片严格限制红色占比，朱砂一现即拉响危机信号。"},
                ],
                "selected_option_id": "opt_drama",
                "locked_canon_note": "已锁定戏剧写实版：严格限制全片红色仅用于朱砂与封条。",
                "iceberg_sensory_slices": [
                    "青布袖口内沿晕着一抹极薄的暗红，靠近火光时竟泛出一点冷冷的紫油光。",
                    "普通土朱碰水便散，这抹红却牢牢咬进了粗棉纱纹理里。",
                ],
                "source_mode": "demo",
            },
        ]

    return {"dossiers": dossiers}


def _step4_characters(ctx: dict[str, Any]) -> dict[str, Any]:
    style = ctx.get("visual_style_lock", {})
    style_zh = style.get("style_prompt_zh", "新国风电影厚涂")
    style_en = style.get("style_prompt_en", "Chinese cinematic painterly impasto")
    neg = style.get("negative_prompt", "lowres, blurry, watermark")
    genre = _detect_genre(ctx.get("seed_idea", ""))

    if genre == "republican":
        chars = [
            {
                "id": "char_1",
                "name": "林知夏",
                "role_tier": "round_lead",
                "archetype": "外柔内韧的白班译电员",
                "background": "二十四岁，前报馆校对员之女。因父亲被冤泄密而极度注重字句精准，在租界电报局白班任职三年。",
                "ghost_wound": "亲眼见父亲因一字错译而被当夜带走，从此对‘差之毫厘’有病理级恐惧。",
                "core_lie": "只要规则守得足够严密，就没有人能毁掉我。",
                "want": "守住白班记录清白，查清是谁篡改了夜班纸带。",
                "need": "学会在残缺真相与规则裂缝里主动承担道德风险。",
                "arc_type": "positive_change",
                "idiolect": "句子简短精确，常先复述对方尾词再反问，激动时会不自觉轻点桌面三下。",
                "trait_sliders": {"restraint": 78, "candor": 32, "empathy": 68, "impulsiveness": 22},
                "relationships": [
                    {"target_name": "顾沉", "attitude": "警惕又隐秘依赖", "tension_source": "她怀疑他改了纸带，却发现对方似乎在替她遮掩。"},
                    {"target_name": "周探长", "attitude": "表面顺从实则戒备", "tension_source": "对方掌握她父亲旧案卷宗。"},
                ],
                "private_agenda": "悄悄查证三处红墨点划是否指向十年前的暗码本。",
                "appearance_description": "清瘦冷白鹅蛋脸，齐耳黑短发别着一枚细旧铜发夹，眼神沉静锐利，指腹有钢笔墨渍。",
                "costume_and_props": "深藏青毛呢立领风衣，内搭浅灰高领针织，腕戴磨砂皮带旧表，随身携红墨钢笔与纸带。",
                "signature_palette": "冷藏青、雾灰、一丝暗红钢笔墨",
                "concept_prompt_zh": f"{style_zh}，人物概念立绘，1936 年民国年轻女译电员，齐耳黑短发别旧铜发夹，深藏青立领毛呢风衣，眼神克制冷峻，指尖沾淡红墨迹，冷雨玻璃窗逆光半身像，极高细节",
                "concept_prompt_en": f"{style_en}, character concept portrait of a 24yo 1936 Chinese female telegraph operator, sharp quiet eyes, chin-length black bob hair with a worn brass hairpin, dark navy wool stand-collar trench coat over muted grey knit, faint crimson ink stain on fingers, cool rainy window rim light",
                "turnaround_sheet_prompt_zh": f"{style_zh}，人物三视图设定表，正面/侧面/背面全身站姿，附带平静/警觉/克制微怒三种表情头像差分，深藏青民国风衣女译电员，纯净浅灰设定底板，无文字水印",
                "turnaround_sheet_prompt_en": f"{style_en}, character turnaround model sheet, front view, side view, back view full body standing poses, plus 3 facial expression insets (calm, alert, restrained anger), 24yo 1936 Chinese female telegraph operator in dark navy wool coat, clean neutral light grey reference background, no text",
                "negative_prompt": neg,
                "visual_anchor_en": "Lin Zhixia, 24yo Chinese woman, chin-length black bob with worn brass hairpin, dark navy wool stand-collar coat, sharp calm eyes",
            },
            {
                "id": "char_2",
                "name": "顾沉",
                "role_tier": "round_lead",
                "archetype": "背负旧债的夜班修线工",
                "background": "三十岁，曾是江宁无线电教官，因掩护学生而自毁前程，流落上海租界做夜班修线工。",
                "ghost_wound": "上一位搭档因信任他而被当街枪杀。",
                "core_lie": "只要我一个人把所有危险扛在暗处，就不会再害死任何人。",
                "want": "瞒过林知夏与探长，独自发出最后一条撤离假电。",
                "need": "接受真正的盟友无法单靠沉默保护。",
                "arc_type": "positive_change",
                "idiolect": "语速慢而低沉，擅长用维修比喻避开正面回答，极少直呼别人全名。",
                "trait_sliders": {"restraint": 88, "candor": 20, "empathy": 72, "impulsiveness": 35},
                "relationships": [
                    {"target_name": "林知夏", "attitude": "克制保护却刻意疏离", "tension_source": "不敢让她知道自己正在冒死替她父亲翻案。"},
                    {"target_name": "周探长", "attitude": "冷漠周旋", "tension_source": "必须演好不起眼的哑巴技工。"},
                ],
                "private_agenda": "确认红墨改痕没有被周探长拍下备份。",
                "appearance_description": "棱角分明的瘦削脸庞，右眉尾一道浅淡旧疤，深灰湿发略凌乱，手指关节粗大布满烫茧。",
                "costume_and_props": "深炭灰帆布工装外套，肩背磨损皮质工具包，领口露旧格子围巾，腰挂黄铜测电笔。",
                "signature_palette": "炭灰、雨湿褐、冷铜色",
                "concept_prompt_zh": f"{style_zh}，人物概念立绘，1936 年民国三十岁夜班修线工，瘦削冷峻，右眉尾浅疤，深炭灰沾雨帆布工装，肩挎旧皮工具包，手里捏着黄铜测电笔，雨夜冷青背光",
                "concept_prompt_en": f"{style_en}, character concept portrait of a 30yo 1936 Chinese male night telegraph lineman, gaunt stoic face, faint scar at outer right eyebrow, damp charcoal canvas work jacket, worn leather tool satchel, brass circuit tester in hand, rainy indigo lighting",
                "turnaround_sheet_prompt_zh": f"{style_zh}，人物三视图设定表，正面/侧面/背面全身站姿，附带冷峻/疲惫/眼神骤紧表情差分，深炭灰民国工装男修线工，纯净浅灰底板，无文字",
                "turnaround_sheet_prompt_en": f"{style_en}, character turnaround model sheet, front side back full body views, plus 3 expression portraits, 30yo Chinese male lineman in damp charcoal canvas jacket with leather tool satchel, neutral light grey sheet background, no text",
                "negative_prompt": neg,
                "visual_anchor_en": "Gu Chen, 30yo gaunt Chinese man, faint scar at right eyebrow, damp charcoal canvas work jacket, worn leather satchel",
            },
            {
                "id": "char_3",
                "name": "周探长",
                "role_tier": "round_support",
                "archetype": "礼貌而锋利的租界督察",
                "background": "四十岁，老练的华捕督察，信奉秩序高于正义，善于在茶杯与笑容里逼人先犯错。",
                "ghost_wound": "年轻时曾因心软放过线人，险些丢掉性命与前途。",
                "core_lie": "人只有利益和把柄，所谓信任只是还没到报价的时候。",
                "want": "在黎明前揪出电报局里的伪电内鬼，向洋上司交差。",
                "need": "正视自己亲手碾碎的最后一丝良知。",
                "arc_type": "fall_tragedy",
                "idiolect": "永远彬彬有礼，喜欢称呼‘各位先生小姐’，尾音轻轻上挑，越危险语气越轻。",
                "trait_sliders": {"restraint": 70, "candor": 40, "empathy": 18, "impulsiveness": 25},
                "relationships": [
                    {"target_name": "林知夏", "attitude": "猫鼠试探", "tension_source": "笃定她父亲旧案能逼她就范。"},
                    {"target_name": "顾沉", "attitude": "隐约疑心", "tension_source": "嫌夜班修线工在雨夜里来得太准时。"},
                ],
                "private_agenda": "不惜抓错一人也要在七点前封口交差。",
                "appearance_description": "圆框金丝眼镜后眼神沉冷，鬓角微霜，唇线薄而常挂礼貌微哂。",
                "costume_and_props": "深褐毛呢长风衣，黑皮手套，呢帽滴雨，指间夹半支将熄香烟。",
                "signature_palette": "深褐、暗金、湿黑",
                "concept_prompt_zh": f"{style_zh}，人物概念立绘，1936 年上海四十岁租界督察，圆框金丝眼镜，鬓角微霜，深褐长呢大衣与黑皮手套，似笑非笑冷锐眼神，民国室内暗光",
                "concept_prompt_en": f"{style_en}, character concept portrait of a 40yo 1936 Chinese police inspector, round gold-rim spectacles, faint silver temples, dark brown wool overcoat, black leather gloves, polite yet chilling smirk, moody noir lighting",
                "turnaround_sheet_prompt_zh": f"{style_zh}，人物三视图设定表，正面/侧面/背面全身站姿，附带礼貌微笑/审视/阴冷三种表情差分，深褐长风衣圆框眼镜督察，浅灰设定底板",
                "turnaround_sheet_prompt_en": f"{style_en}, character turnaround model sheet, front side back full body views, plus 3 expression portraits, 40yo Chinese inspector in dark brown overcoat and round spectacles, neutral light grey background, no text",
                "negative_prompt": neg,
                "visual_anchor_en": "Inspector Zhou, 40yo Chinese man, round gold-rim spectacles, dark brown wool overcoat, black leather gloves",
            },
        ]
    else:
        chars = [
            {
                "id": "char_1",
                "name": "沈砚",
                "role_tier": "round_lead",
                "archetype": "明察秋毫却畏惧人情债的落第账房",
                "background": "二十八岁，曾连考三次算学与乡试失利，凭一手听银辩伪与复核奇才在漕运码头的旧银号混口饭吃。随身揣一只裂口粗青瓷盖碗。",
                "ghost_wound": "七年前父亲因轻信同乡担保官银而破产含冤离世，临终紧攥一本烂账。",
                "core_lie": "只要我算尽每一笔利益、绝不再欠任何人情，就不会重蹈父亲覆辙。",
                "want": "查明沉船亏空真凶，全身而退并保住母亲在城外的微薄田产。",
                "need": "明白真正的账算在人心上——为了值得守护的公道，必须敢于押上自己。",
                "arc_type": "positive_change",
                "idiolect": "言谈克制带账房冷幽默，爱用‘成色’‘折耗’‘记账’作比，慌乱时会无意识摩挲袖中铜钱。",
                "trait_sliders": {"restraint": 74, "candor": 35, "empathy": 62, "impulsiveness": 28},
                "relationships": [
                    {"target_name": "裴照", "attitude": "昔日挚友 → 惊疑防备", "tension_source": "曾视他为唯一靠得住的兄长，却在其袖口看见西域朱砂。"},
                    {"target_name": "严督粮", "attitude": "屈辱周旋、暗藏反击", "tension_source": "督粮官手里攥着沈砚全家的身家命脉。"},
                ],
                "private_agenda": "宁愿拖延封账也要搞清裴照究竟是被胁迫还是主动叛变。",
                "appearance_description": "清瘦冷峻书生相，青布束发微散几缕，眉眼低垂时显得温吞，抬眼一瞬寒光毕露，右手拇指与食指覆满算盘铜钱老茧。",
                "costume_and_props": "洗得发白的青灰粗布棉长衫，外罩磨损深蓝直裰半臂，腰悬磨亮小铜锤与铁头小算盘，手持裂口青瓷盖碗。",
                "signature_palette": "旧青灰、深靛蓝、暗铜色",
                "concept_prompt_zh": f"{style_zh}，人物概念立绘，晚明二十八岁落第账房男子，清瘦克制书生骨相，微散青布束发，洗旧青灰棉长衫配深靛半臂，指腹带茧，手持裂口青瓷盖碗，腰悬小铜锤，冬夜茶肆炉火侧逆光",
                "concept_prompt_en": f"{style_en}, character concept portrait of a 28yo late Ming Chinese destitute accountant scholar, lean composed features, slightly loose dark indigo hair ribbon, faded slate-grey cotton robe under dark indigo vest, calloused fingers holding a cracked celadon lidded teacup, tiny brass hammer at waist, dim brazier rim lighting",
                "turnaround_sheet_prompt_zh": f"{style_zh}，人物三视图设定表，正面/侧面/背面全身站姿，附带垂眸算计/惊觉失色/冷然决断三种面部表情差分，青灰晚明账房服饰，纯净浅灰设定底板，无文字",
                "turnaround_sheet_prompt_en": f"{style_en}, character turnaround model sheet, front view side view back view full body standing poses, plus 3 expression portraits (calculating, startled, resolute), 28yo late Ming scholar in faded slate-grey robe and dark indigo vest, clean neutral light grey reference background, no text",
                "negative_prompt": neg + ", flashy golden armor, modern glasses, exaggerated anime hair",
                "visual_anchor_en": "Shen Yan, 28yo lean late Ming scholar, dark indigo hair ribbon, faded slate-grey robe, dark indigo vest, small brass hammer at waist",
            },
            {
                "id": "char_2",
                "name": "裴照",
                "role_tier": "round_lead",
                "archetype": "外热内冷、藏着秘密伤疤的押运旧友",
                "background": "三十一岁，沈砚少年同窗，弃文从武投效漕司十年，如今是负责押运此批赈灾官银的副校尉，熟谙码头暗规。",
                "ghost_wound": "三年前因顶撞上司差点连累全家充军，从此学会把所有软肋死死咽进肚里。",
                "core_lie": "只要我独自肮脏到底，就能把沈砚这种干净人护在外面。",
                "want": "瞒过沈砚逼他尽快签字脱身，独自应付严督粮的清洗。",
                "need": "信任昔日挚友其实足以与自己并肩掀翻旧桌。",
                "arc_type": "positive_change",
                "idiolect": "平日爽朗短促，一旦触及红线就会猛然沉默或转移到天气茶水温冷上。",
                "trait_sliders": {"restraint": 82, "candor": 22, "empathy": 78, "impulsiveness": 45},
                "relationships": [
                    {"target_name": "沈砚", "attitude": "表面严厉疏离，实则拼命保全", "tension_source": "不敢说出自己袖口朱砂其实是截获的假封条证据。"},
                    {"target_name": "严督粮", "attitude": "隐忍伺机反噬", "tension_source": "必须伪装成听话的押运鹰犬。"},
                ],
                "private_agenda": "借茶肆碰面给沈砚留一道暗号提醒他隔墙有耳，绝不让旧友牵扯进死局。",
                "appearance_description": "高挑挺拔武官轮廓，下颌冷硬带青须，眉骨一道旧刀痕，双手骨节分明常带冻疮。",
                "costume_and_props": "玄青色旧棉甲罩袍，肩披磨损暗灰羊皮披领，宽革带悬朴刀，右袖口内侧暗沾一点深红西域朱砂。",
                "signature_palette": "玄青、冷灰、隐秘一抹深紫红朱砂",
                "concept_prompt_zh": f"{style_zh}，人物概念立绘，晚明三十一岁漕司押运武官，挺拔冷硬，眉骨浅旧刀痕，玄青棉甲罩袍与暗灰羊皮领，腰悬旧朴刀，右袖口内沿隐约一抹深红朱砂，冷雾码头暗光",
                "concept_prompt_en": f"{style_en}, character concept portrait of a 31yo late Ming Chinese escort officer, tall stoic jawline, faint old scar on brow bone, dark charcoal-indigo padded coat with worn grey sheepskin collar, wide leather belt with dao saber, subtle smudge of deep crimson cinnabar on inner right cuff, cold foggy twilight",
                "turnaround_sheet_prompt_zh": f"{style_zh}，人物三视图设定表，正面/侧面/背面全身站姿，附带淡然掩饰/焦虑隐忍/决绝拔刀三种表情差分，玄青棉甲武官，浅灰设定底板，无文字",
                "turnaround_sheet_prompt_en": f"{style_en}, character turnaround model sheet, front side back full body views, plus 3 expression portraits, 31yo late Ming officer in dark charcoal-indigo padded coat and sheepskin collar, clean light grey background, no text",
                "negative_prompt": neg + ", neon armor, European plate mail",
                "visual_anchor_en": "Pei Zhao, 31yo tall late Ming officer, brow bone scar, dark charcoal-indigo padded coat, worn grey sheepskin collar, dao saber at waist",
            },
            {
                "id": "char_3",
                "name": "严督粮",
                "role_tier": "round_support",
                "archetype": "笑面如佛、以规矩杀人的官僚对手",
                "background": "五十岁，浸淫漕司二十余载的督粮侍郎幕僚长，深谙‘程序无错即无人可罪’的保命哲学。",
                "ghost_wound": "年轻时亲眼见清官同僚因一句实话被活活饿死在牢里。",
                "core_lie": "善意救不了饥民，只有无懈可击的账面数字能活下去。",
                "want": "在三更封河前拿到沈砚画押的勘合符，抹平十万两银船亏空。",
                "need": "面对被他当作数字抹去的每一条活生生的灾民命。",
                "arc_type": "fall_tragedy",
                "idiolect": "满口体恤与体面话，总说‘本官也是为你好’，语气温润却步步紧逼。",
                "trait_sliders": {"restraint": 90, "candor": 28, "empathy": 15, "impulsiveness": 12},
                "relationships": [
                    {"target_name": "沈砚", "attitude": "居高临下利用", "tension_source": "需要沈砚的名声背书，又忌惮他耳力太灵。"},
                    {"target_name": "裴照", "attitude": "暗中盯梢", "tension_source": "怀疑裴照私藏了那盒西域朱砂。"},
                ],
                "private_agenda": "随时准备把沉船罪名全部扣到沈砚或裴照一人头上。",
                "appearance_description": "清癯儒雅五十余岁文官，山羊短须修剪整齐，双目半垂时像打盹的老鹤，笑纹里藏着寒意。",
                "costume_and_props": "绛墨暗纹缎面鹤氅，内着深青官袍，暖手黄铜手炉不离掌心。",
                "signature_palette": "绛墨、冷青、暗金手炉",
                "concept_prompt_zh": f"{style_zh}，人物概念立绘，晚明五十岁笑面权臣文官，清癯瘦削，修剪整齐山羊短须，绛墨暗纹缎面大氅配深青官袍，掌心捧一只温暗黄铜手炉，半垂眼睑冷笑，暗室灯笼侧光",
                "concept_prompt_en": f"{style_en}, character concept portrait of a 50yo late Ming Chinese corrupt senior official, thin refined face, neat short goatee, dark plum-charcoal silk patterned cloak over deep slate official robe, clutching a warm brass hand warmer, half-lidded calculating eyes, dim lantern side light",
                "turnaround_sheet_prompt_zh": f"{style_zh}，人物三视图设定表，正面/侧面/背面全身站姿，附带慈和假笑/审视压迫/阴狠冷厉三种表情差分，绛墨大氅文官，纯净浅灰设定底板",
                "turnaround_sheet_prompt_en": f"{style_en}, character turnaround model sheet, front side back full body views, plus 3 expression portraits, 50yo late Ming official in dark plum-charcoal cloak holding brass hand warmer, clean light grey background, no text",
                "negative_prompt": neg,
                "visual_anchor_en": "Official Yan, 50yo thin late Ming official, neat goatee, dark plum-charcoal silk cloak, brass hand warmer",
            },
        ]

    return {"characters": chars}


def _step4_tune(ctx: dict[str, Any]) -> dict[str, Any]:
    char = dict(ctx.get("character") or {})
    sliders = ctx.get("trait_sliders") or char.get("trait_sliders") or {}
    restraint = int(sliders.get("restraint", 65))
    candor = int(sliders.get("candor", 35))
    empathy = int(sliders.get("empathy", 55))
    impulsiveness = int(sliders.get("impulsiveness", 30))

    style_desc = []
    style_desc.append("情绪极度内收、喜怒不形于色" if restraint >= 60 else "情绪外露直接、压迫感强")
    style_desc.append("说话一针见血、少绕弯子" if candor >= 55 else "善用反问、留白与顾左右而言他")
    style_desc.append("内心柔软易受旧情牵绊" if empathy >= 55 else "冷酷理性、凡事先计代价")
    style_desc.append("危急时刻敢于赌命掀桌" if impulsiveness >= 55 else "谋定而后动、习惯后手退路")

    char["trait_sliders"] = {
        "restraint": restraint,
        "candor": candor,
        "empathy": empathy,
        "impulsiveness": impulsiveness,
    }
    char["idiolect"] = "；".join(style_desc) + "。"
    return {"character": char}


def _step5_plot(ctx: dict[str, Any]) -> dict[str, Any]:
    discourse_units = ctx.get("discourse_units") or []
    characters = ctx.get("characters") or []
    scene_assets = ctx.get("scene_assets") or []
    dossiers = ctx.get("research_dossiers") or []

    c_ids = [c["id"] for c in characters]
    c_names = [c["name"] for c in characters]
    loc_ids = [l["id"] for l in scene_assets] or [""]
    dos_ids = [d["id"] for d in dossiers]

    c1 = c_ids[0] if len(c_ids) > 0 else "char_1"
    c2 = c_ids[1] if len(c_ids) > 1 else c1
    c3 = c_ids[2] if len(c_ids) > 2 else c2

    n1 = c_names[0] if len(c_names) > 0 else "主角"
    n2 = c_names[1] if len(c_names) > 1 else "旧友"
    n3 = c_names[2] if len(c_names) > 2 else "对手"

    beats = [
        ("生死 ↔ 绝境", "+", "-", 8, "S", "风雪压境，退路已封；督粮限令与旧友命运撞在一起。", "对方骤然摊出半枚撕破的红封条。", [c1, c2, c3]),
        ("安宁 ↔ 危机", "+", "-", 5, "A", "夜幕初降，看似普通的核账差事暗藏杀机。", "限时签字的口头威胁落下。", [c1, c3]),
        ("怀疑 ↔ 惊觉", "-", "+", 6, "A", "暗线潜伏的往事浮现，朱砂与暗号来源初露端倪。", "一封越界密信突然交到手中。", [c2, c3]),
        ("信任 ↔ 裂痕", "+", "-", 7, "S", "冬夜茶肆炭烟缭绕，两人各自携带着不对称的情报落座试探。", "炉火爆星照亮右袖口一抹异常紫红朱砂，杯盖暗号被误读。", [c1, c2]),
        ("盲区 ↔ 真相", "-", "+", 9, "S", "冰面浮光与叩银闷响形成铁证，所有退路在三更前封死。", "旧友做出出乎意料的舍身之举，击穿主角核心谎言。", [c1, c2, c3]),
        ("破灭 ↔ 希望", "-", "+", 7, "A", "黎明微裂的河冰上，账面被撕开一道口子，旧人转身走入寒雾。", "留下一枚带裂纹的器物回响开篇。", [c1, c2]),
    ]

    scene_cards = []
    for idx, du in enumerate(discourse_units or [{"id": f"disc_{i+1}", "discourse_order": i + 1, "fabula_event_id": f"fab_{i+1}", "label": f"第 {i+1} 场", "duration_mode": "scene"} for i in range(6)]):
        b = beats[idx % len(beats)]
        axis, v_start, v_end, tension, tier, circ, press, parts = b
        pov_id = c1
        if du.get("pov_character_name"):
            for c in characters:
                if c["name"] == du["pov_character_name"]:
                    pov_id = c["id"]
                    break
        scene_cards.append(
            {
                "id": f"scene_{idx + 1}",
                "discourse_order": du.get("discourse_order", idx + 1),
                "fabula_event_id": du.get("fabula_event_id", ""),
                "title": du.get("label", f"第 {idx + 1} 场"),
                "strand": "B线" if "B线" in du.get("narrative_device", "") else ("A/B合流" if idx == 4 else "A线"),
                "location_asset_id": loc_ids[idx % len(loc_ids)],
                "pov_character_id": pov_id,
                "participant_ids": parts,
                "scene_tier": tier,
                "value_axis": axis,
                "value_start": v_start,
                "value_end": v_end,
                "tension_score": tension,
                "duration_mode": du.get("duration_mode", "scene"),
                "given_circumstances": circ,
                "inciting_pressure": press,
                "attached_dossier_ids": dos_ids[:2] if idx in (0, 3, 4) else dos_ids[:1],
                "attached_foreshadowing_ids": ["fs_1", "fs_2"] if idx in (3, 4) else ["fs_1"],
                "objective_summary": f"通过「{du.get('narrative_device', '正叙')}」完成价值电荷翻转（{axis}: {v_start}→{v_end}），在张力 {tension}/10 下推进核心弧光。",
            }
        )

    foreshadowing = [
        {
            "id": "fs_1",
            "title": "压杯盖 / 暗码停顿暗号",
            "plant_scene_id": scene_cards[1]["id"] if len(scene_cards) > 1 else "scene_1",
            "reinforce_scene_ids": [scene_cards[3]["id"]] if len(scene_cards) > 3 else [],
            "payoff_scene_id": scene_cards[4]["id"] if len(scene_cards) > 4 else "scene_1",
            "status": "reinforced",
            "detail_note": "初现时看似寻常习惯，关键场次被误读酿成裂痕，终局成为彼此默契的救命信号。",
        },
        {
            "id": "fs_2",
            "title": "右袖口西域朱砂微痕",
            "plant_scene_id": scene_cards[2]["id"] if len(scene_cards) > 2 else "scene_1",
            "reinforce_scene_ids": [scene_cards[3]["id"]] if len(scene_cards) > 3 else [],
            "payoff_scene_id": scene_cards[-1]["id"] if scene_cards else "scene_1",
            "status": "planted",
            "detail_note": "只有在近距离炭火暖光下才泛出冷紫油光，引导误判后再反转真凶身份。",
        },
    ]

    epistemic_facts = [
        {
            "id": "fact_1",
            "label": "底仓/纸带已被人为掉包篡改",
            "objective_truth": "真实物证在封河/发报前夜已被调包，幕后黑手正催促双签封口。",
            "character_states": {
                c1: "suspected",
                c2: "known",
                c3: "known",
            },
            "false_beliefs": {},
        },
        {
            "id": "fact_2",
            "label": f"{n2}袖口/纸带红痕的真实来源",
            "objective_truth": f"{n2}其实是在暗中拦截{n3}的假证据时不小心沾染的，并非共犯。",
            "character_states": {
                c1: "believed_false",
                c2: "known",
                c3: "suspected",
            },
            "false_beliefs": {
                c1: f"{n1}确信{n2}已经私下收了{n3}的好处，红痕正是两人秘密串通的铁证。",
            },
        },
        {
            "id": "fact_3",
            "label": f"{n3}早已在门外布置暗哨监听",
            "objective_truth": f"{n3}的眼线正守在门帘外侧，只要屋内两人挑明真相就会当场发难。",
            "character_states": {
                c1: "unknown",
                c2: "known",
                c3: "known",
            },
            "false_beliefs": {},
        },
    ]

    return {
        "scene_cards": scene_cards,
        "foreshadowing": foreshadowing,
        "epistemic_facts": epistemic_facts,
    }


def _step6_theater_batch(ctx: dict[str, Any]) -> dict[str, Any]:
    participants = ctx.get("participants") or []
    scene = ctx.get("scene") or {}
    mood = ctx.get("mood_directive") or "克制试探、暗流涌动"
    a_id = participants[0]["id"] if len(participants) > 0 else "char_1"
    a_name = participants[0]["name"] if len(participants) > 0 else "沈砚"
    b_id = participants[1]["id"] if len(participants) > 1 else a_id
    b_name = participants[1]["name"] if len(participants) > 1 else "裴照"
    genre = _detect_genre(ctx.get("seed_idea", ""))

    if genre == "republican":
        turns = [
            {
                "turn_index": 1,
                "speaker_id": a_id,
                "speaker_name": a_name,
                "kind": "character",
                "internal_subtext": f"【情绪：{mood}】那三处红墨点划力道极稳，绝对是内行人为改动。先试探他知不知道昨晚漏电的事，别亮出原稿。",
                "external_action": "指尖轻轻推过一只微凉的瓷杯，目光垂落在杯沿水汽上，语气平静得没有波澜。",
                "dialogue": "昨晚雨大，东线又串了三秒杂音。你修线的时候，没听见哪一段节奏怪得不对劲吗？",
                "value_progress_note": "开场试探（信任+）",
            },
            {
                "turn_index": 2,
                "speaker_id": b_id,
                "speaker_name": b_name,
                "kind": "character",
                "internal_subtext": "玻璃隔断外那双皮靴刚刚停在第三级楼梯口，绝不能在嘴上承认改了点划，只能敲桌提醒她别往深里问。",
                "external_action": "不动声色地把湿外套往椅背一搭，左手压住纸带卷盘边缘，指节轻叩了两下桌面。",
                "dialogue": "潮气钻进铜轴，发报键本来就会发滞。这种天气里，听错三个音节不稀奇，少往底单上乱记省事。",
                "value_progress_note": "隐秘警示被曲解",
            },
            {
                "turn_index": 3,
                "speaker_id": "director",
                "speaker_name": "舞台导演",
                "kind": "director_event",
                "internal_subtext": "",
                "external_action": "【环境扰动】走廊灯管骤然暗了一瞬，窗外冷光闪过，绿玻璃台灯恰好照亮对方袖口沾着的一抹暗红钢笔墨。",
                "dialogue": "",
                "value_progress_note": "导演投喂细节施压",
            },
            {
                "turn_index": 4,
                "speaker_id": a_id,
                "speaker_name": a_name,
                "kind": "character",
                "internal_subtext": "果然是他……红墨渍连袖口都没擦干净，刚才那句‘少往底单上记’根本是在护着自己脱身！",
                "external_action": "呼吸一窒，迅速收回目光，右手死死扣住口袋里的红墨钢笔帽，声音冷了半度。",
                "dialogue": "是啊，省事。省到连不该少掉的那十三个字，也能当成雨夜漏电一笔抹掉？",
                "value_progress_note": "裂痕显现（信任动摇）",
            },
            {
                "turn_index": 5,
                "speaker_id": b_id,
                "speaker_name": b_name,
                "kind": "character",
                "internal_subtext": "坏了，她完全误读了红墨来源！可楼梯口的人还在听，此刻一旦辩白，两人都得进探长审讯室。",
                "external_action": "下颌微紧，沉默两息后猛地起身抓起工具包，背影挡住了窗外一瞬斜照进来的探照灯光。",
                "dialogue": "底单你要留，便自己签满名字锁进柜里。今晚这班雨线，我修到这儿为止。",
                "value_progress_note": "价值翻转完成（信任+ → 猜忌-）",
            },
        ]
    else:
        turns = [
            {
                "turn_index": 1,
                "speaker_id": a_id,
                "speaker_name": a_name,
                "kind": "character",
                "internal_subtext": f"【情绪：{mood}】底舱那几箱官银敲着发闷，绝不是水浸的缘故。他刚才坐下时右袖缩得太急——先拿茶水暖场，看他敢不敢接话。",
                "external_action": "提壶替对面添了半盏热茶，水线细长未溅，眼神却只停留在青瓷盏沿那道细微暗裂上。",
                "dialogue": "封河前的水比刀子还冷。老兄押了十趟漕，就没听出昨晚那批箱子落水时，沉得比往年急了些？",
                "value_progress_note": "试探起手（信任+）",
            },
            {
                "turn_index": 2,
                "speaker_id": b_id,
                "speaker_name": b_name,
                "kind": "character",
                "internal_subtext": "厚蓝布帘外头那股劣质檀香是严督粮随从的！我绝不能提铅芯银锭，只能借杯盖暗号劝他立刻闭嘴别蹚浑水。",
                "external_action": "咳嗽了一声避开热汽，指尖沾着残茶轻轻一拨，把杯盖斜斜压在盏沿边缘。",
                "dialogue": "冰面厚薄年年不一样，听声儿做不得数。茶凉了伤胃，你这趟查完早些画押回去，别在风口里耗着。",
                "value_progress_note": "杯盖暗号投放（双方信息差拉满）",
            },
            {
                "turn_index": 3,
                "speaker_id": "director",
                "speaker_name": "舞台导演",
                "kind": "director_event",
                "internal_subtext": "",
                "external_action": "【考据细节扰动】泥炭炉里一块劣质黑炭猛然爆出火星，呛烟扑面；火光跃起一瞬，照亮了对方右袖口内沿晕开的一抹泛紫油光的西域朱砂。",
                "dialogue": "",
                "value_progress_note": "导演加压（刀锋细节触发误判）",
            },
            {
                "turn_index": 4,
                "speaker_id": a_id,
                "speaker_name": a_name,
                "kind": "character",
                "internal_subtext": "那是西域朱砂……寻常漕司哪来这种油泥？难怪他催我早点画押，连压杯盖都在提醒我别多管闲事！",
                "external_action": "借着被炭烟呛咳的动作侧过脸，手指死死扣紧膝上粗布衣襟，再抬头时嘴角噙着一抹极淡冷笑。",
                "dialogue": "画押自然容易，可我这双算账的耳朵认死理——土朱碰水便散，唯有贵人袖口那种西域朱砂，连江风都吹不淡呢。",
                "value_progress_note": "鸿沟爆裂（试探 → 摊牌锋芒）",
            },
            {
                "turn_index": 5,
                "speaker_id": b_id,
                "speaker_name": b_name,
                "kind": "character",
                "internal_subtext": "他竟然真看清了朱砂！若我现在冲出去翻帘抓眼线，必然逼严督粮提前灭口；可若顺着他的误解承认，他或许反而会警惕退开……",
                "external_action": "眼神骤然一寒，指节压得木桌轻响，却反手将桌上的裂口青瓷盏扣回托盘，起身撩帘前留下一句冷话。",
                "dialogue": "沈兄既然眼这么尖，那三更鼓响前，最好先问问自己那笔老娘的田产账，还经不经得起翻。",
                "value_progress_note": "价值翻转完成（信任+ → 裂痕-）",
            },
        ]

    rebellion = {
        "triggered": True,
        "rebel_character_name": b_name,
        "reason": f"基于角色档案「核心谎言：独自把肮脏扛在暗处护住{a_name}」与认识论约束（门帘外有暗哨），{b_name}拒绝在大纲要求的此刻低头认罪或温情坦白，反而选择了用冷话激将逼{a_name}退局。",
        "original_plan": f"{b_name}在本场中段被动露怯，被{a_name}套出真账线索。",
        "emergent_direction": f"{b_name}反向施压制造更大误会，把戏剧反讽与双人张力推高到下一场对决。",
        "option_adapt_summary": f"顺应{b_name}的硬核涌现：保留这次彻底决裂的震撼收束，下一场让{a_name}在独自查证时才震惊发现{b_name}暗中留的救命后手。",
        "option_pressure_summary": "加大外部必然性压力：安排门外暗哨直接撞帘而入，迫使两人在生死一线间被迫临时联手。",
        "resolution": None,
    }

    return {
        "turns": turns,
        "completed": True,
        "value_turn_achieved": True,
        "rebellion": rebellion,
    }


def _step6_complications(ctx: dict[str, Any]) -> dict[str, Any]:
    return {
        "cards": [
            {
                "id": "comp_1",
                "title": "劣炭爆星照见破绽",
                "kind": "director_event",
                "content": "泥炭炉里猛然炸响火星，呛人青烟扑面，一闪而过的暖光骤然照亮对手指节/袖口残留的细微朱砂或红墨痕迹。",
                "theory_tag": "考据感官扰动",
            },
            {
                "id": "comp_2",
                "title": "门帘外脚步逼近",
                "kind": "director_event",
                "content": "厚布帘外忽然响起湿沉的靴声与一声刻意压低的干咳，来人并未推门，只在冷风里停了三息。",
                "theory_tag": "希区柯克悬念加压",
            },
            {
                "id": "comp_3",
                "title": "递送私密线索（信息不对称）",
                "kind": "director_whisper",
                "content": "你余光忽然瞥见桌脚阴影里掉落着半枚带着湿泥的折角纸条，对方似乎还没察觉它滑出来了。",
                "theory_tag": "认识论信息雾",
            },
        ]
    }


def _step6_reaction(ctx: dict[str, Any]) -> dict[str, Any]:
    participants = ctx.get("participants") or []
    intervention = ctx.get("intervention") or {}
    next_index = int(ctx.get("next_index", 6))
    a_id = participants[0]["id"] if participants else "char_1"
    a_name = participants[0]["name"] if participants else "沈砚"
    b_id = participants[1]["id"] if len(participants) > 1 else a_id
    b_name = participants[1]["name"] if len(participants) > 1 else "裴照"
    content = intervention.get("content", "")

    return {
        "turns": [
            {
                "turn_index": next_index,
                "speaker_id": a_id,
                "speaker_name": a_name,
                "kind": "character",
                "internal_subtext": f"刚刚那一下异动（「{content[:22]}」）绝非巧合——机会只有两息，我必须稳住呼吸顺势落子。",
                "external_action": "指尖极轻地在桌面一按，眼角不动声色地扫向门槛方向，半句未说完的话咽回喉间。",
                "dialogue": "窗缝风大，你我再说下去，恐怕茶没凉，外头的人先听出滋味了。",
                "value_progress_note": "承接导演扰动，张力拉升",
            },
            {
                "turn_index": next_index + 1,
                "speaker_id": b_id,
                "speaker_name": b_name,
                "kind": "character",
                "internal_subtext": "他果然反应极快。既然局已破开一道缝，再装下去反而显假。",
                "external_action": "缓缓放下手中器物，目光终于直视对方眼底，压低嗓音几乎贴着烟气吐出五个字。",
                "dialogue": "三更前别签字。",
                "value_progress_note": "潜台词短暂穿透迷雾",
            },
        ]
    }


def _step7_deliverables(ctx: dict[str, Any]) -> dict[str, Any]:
    scene = ctx.get("scene") or {}
    style = ctx.get("visual_style_lock") or {}
    style_zh = style.get("style_prompt_zh", "新国风电影厚涂")
    style_en = style.get("style_prompt_en", "Chinese cinematic painterly impasto")
    neg = style.get("negative_prompt", "lowres, blurry, watermark")
    loc_asset = ctx.get("location_asset") or {}
    loc_name = loc_asset.get("name", "封河前夜渡口茶肆")
    loc_anchor = loc_asset.get("visual_anchor_en", "late Ming riverside tea house, clay charcoal brazier, indigo cotton curtain")
    chars = ctx.get("participants") or []
    pov_name = ctx.get("pov_name") or (chars[0]["name"] if chars else "沈砚")
    c1 = chars[0] if len(chars) > 0 else {"name": "沈砚", "visual_anchor_en": "Shen Yan, 28yo lean late Ming scholar, faded slate-grey robe"}
    c2 = chars[1] if len(chars) > 1 else c1
    c1_name, c2_name = c1["name"], c2["name"]
    genre = _detect_genre(ctx.get("seed_idea", ""))

    if genre == "republican":
        novel_prose = (
            f"雨是在十点过后骤然砸密的。{loc_name}的铁框高窗结了一层冷雾，绿玻璃台灯把桌面截成两块——一块是焦黄的打孔纸带，一块是沉入靛青阴影的木纹。\n\n"
            f"{pov_name}指尖推过那只微凉的瓷杯，视线并未立刻抬起。“昨晚雨大，东线又串了三秒杂音。你修线的时候，没听见哪一段节奏怪得不对劲吗？”\n\n"
            f"{c2_name}把滴水的灰呢外套搭上椅背，左手顺势压住了纸带卷盘边缘，指节在木桌上极轻地叩了两下。“潮气钻进铜轴，发报键本来就会发滞。少往底单上乱记省事。”\n\n"
            f"话音未落，走廊灯管骤然暗了一瞬。冷白闪电扫过玻璃墙，正巧落在了{c2_name}右袖口那一点未干透的暗红钢笔墨上。{pov_name}呼吸一滞，没有再追问。她垂下眼，右手无声扣紧了口袋里那支红墨钢笔帽——原本温热的一丝旧情，在铁窗雨声里陡然冻裂。\n\n"
            f"“是啊，省事。”她听见自己的声音轻得像刀背擦过玻璃，“省到连不该少掉的那十三个字，也能一笔抹掉？”\n\n"
            f"{c2_name}下颌微紧，沉默两息，猛地抓起皮工具包挡住了窗外一瞬斜射进来的探照光：“今晚这班雨线，我修到这儿为止。”门轴轻响，只余一卷被压平的打孔纸带静静躺在台灯昏黄的光圈边缘。"
        )
        screenplay = (
            f"内 · {loc_name} · 夜（暴雨）\n\n"
            f"△ 高窗雨痕纵横。绿玻璃台灯亮着，微黄光圈切开潮湿纸带卷盘与黄铜发报键。\n"
            f"△ {c1_name}推过一只微凉瓷杯，视线垂落在杯沿水汽。\n\n"
            f"{c1_name}（克制，语速平稳）\n昨晚雨大，东线又串了三秒杂音。你修线的时候，没听见哪一段节奏怪得不对劲吗？\n\n"
            f"△ {c2_name}把湿外套搭上椅背，左手压住纸带边缘，指节轻叩桌面两下。\n\n"
            f"{c2_name}（低声，眼神略偏）\n潮气钻进铜轴，发报键本来就会发滞。少往底单上乱记省事。\n\n"
            f"△ 走廊灯管骤闪暗灭！冷光划过，骤然照亮{c2_name}右袖口一抹暗红钢笔墨。\n"
            f"△ 特写：{c1_name}手指扣紧口袋里的钢笔帽，指节泛白。\n\n"
            f"{c1_name}（声音冷了半度）\n省到连不该少掉的那十三个字，也能一笔抹掉？\n\n"
            f"△ {c2_name}沉默两息，抓起工具包起身，背影截断窗外探照光。\n\n"
            f"{c2_name}\n今晚这班雨线，我修到这儿为止。\n\n"
            f"△ 门帘落下。红墨纸带孤零零停在台灯光圈边。\n（切黑）"
        )
    else:
        novel_prose = (
            f"封河前的风刮过运河冰面，掀动{loc_name}门口那道厚重的蓝布棉帘，漏进几星碎雪与刺鼻的铁锈腥气。泥炭小炉里燃着劣质黑炭，青烟沿着熏黑的木梁慢慢散开。\n\n"
            f"{pov_name}提壶替对面添了半盏热茶，水线细长，一滴未溅。目光却只落在青瓷盖碗沿口那道极细的冰裂暗纹上。“封河前的水比刀子还冷。老兄押了十趟漕，就没听出昨晚那批箱子落水时，沉得比往年急了些？”\n\n"
            f"{c2_name}咳了一声，避开蒸腾的热汽，指尖沾着残茶轻轻一拨——青瓷杯盖斜斜压在了盏沿边缘。“冰面厚薄年年不一样，听声儿做不得数。你这趟查完早些画押回去，别在风口里耗着。”\n\n"
            f"{pov_name}正待接话，炉膛里一块劣炭猛然噼啪爆出火星，一阵苦烟呛得两人同时微偏过头。跃起的火光只亮了一瞬，却清清楚楚照出了{c2_name}右袖口内沿晕开的那一抹暗红。寻常县衙封条用的土朱碰水便散，绝不会在冷暗里泛出那样的紫油光。\n\n"
            f"是西域朱砂。{pov_name}指尖骤然扣紧了膝上粗布衣襟，借着咳嗽压下翻涌的寒意。再抬眼时，嘴角只余一抹极淡的凉笑：“画押自然容易。可我这双算账的耳朵认死理——土朱碰水便散，唯有贵人袖口那种西域朱砂，连江风都吹不淡呢。”\n\n"
            f"炉火渐暗。{c2_name}下颌紧绷如铁，压在木桌上的指节发出极轻的一声骨响，反手将裂口青瓷盏扣回托盘。撩起棉帘踏入风雪前，他回过半张被冷月切开的脸：“沈兄既然眼这么尖，那三更鼓响前，最好先问问自己那笔老娘的田产账，还经不经得起翻。”"
        )
        screenplay = (
            f"内 · {loc_name} · 夜（封河前夜）\n\n"
            f"△ 蓝布棉帘被北风掀动一角，碎雪混河雾涌入。泥炭炉吐出细薄黑炭青烟。\n"
            f"△ {c1_name}稳稳提壶倒茶，目光垂在青瓷盖碗的细微裂纹上。\n\n"
            f"{c1_name}（声调平缓）\n封河前的水比刀子还冷。老兄押了十趟漕，就没听出昨晚那批箱子落水时，沉得比往年急了些？\n\n"
            f"△ {c2_name}干咳一声，指尖沾残茶轻拨，将杯盖斜压在杯沿（特写：轻响）。\n\n"
            f"{c2_name}（克制回避）\n冰面厚薄年年不一样，听声儿做不得数。你这趟查完早些画押回去。\n\n"
            f"△ 泥炭炉猛然爆出火星！呛烟腾起，火光一闪照亮{c2_name}右袖口内沿一抹泛紫油光的西域朱砂。\n"
            f"△ 特写：{c1_name}借咳嗽侧脸，右手死死抓紧膝上粗布衣襟。\n\n"
            f"{c1_name}（冷笑微抬眼）\n土朱碰水便散，唯有贵人袖口那种西域朱砂，连江风都吹不淡呢。\n\n"
            f"△ 沉默两息。{c2_name}反手扣回盖碗，起身掀帘步入风雪，冷月切开半张侧脸。\n\n"
            f"{c2_name}（声音极低）\n三更鼓响前，先问问自己那笔老娘的田产账，还经不经得起翻。\n\n"
            f"△ 棉帘重重落下，炉火噼啪熄灭一粒红星。\n（切黑）"
        )

    shots_raw = [
        {
            "shot_number": 1,
            "duration_sec": 3.5,
            "shot_size": "大远景转中景",
            "camera_angle": "门外低机位平推",
            "camera_movement": "缓推穿过棉帘/门框",
            "visual_focus": "前 3 秒强视觉钩子：冷蓝风雪与暖黄小炉强对比建立空间压迫",
            "storyboard_script_prompt": f"从寒雾中缓推穿过晃动门帘进入{loc_name}，热汽、青烟与冷雾交撞，{c1_name}与{c2_name}分坐光影两侧沉默对峙。",
            "frame_zh": f"电影广角开场镜头，穿过冷风掀动的厚布门帘望进{loc_name}，炉火暖光与室外冷靛蓝雪雾剧烈对比，两人分坐粗木桌两侧形成隐秘对峙构图",
            "frame_en": f"wide establishing shot pushing past wind-swayed curtain into {loc_anchor}, stark warm amber brazier light versus cold slate-blue mist, two silhouettes facing silently across rough wooden table",
            "end_en": f"medium two-shot inside {loc_anchor}, thin charcoal smoke drifting between two guarded men across the table",
            "i2v_zh": "门帘被寒风剧烈掀动吹进碎雪，镜头匀速向前推进，茶肆炉火微弱摇曳，青烟在光柱里缓缓升腾，人物几乎静止。",
            "i2v_en": "slow dolly-in camera movement passing a wind-swayed curtain with drifting snow dust, flickering warm brazier flame, thin charcoal smoke rising through volumetric light beams, tense stillness",
            "speaker_name": "",
            "dialogue_line": "",
            "voice_direction": "环境留白",
            "narration": "",
            "sfx": "凛冽江风呼啸 + 木门帘沉重拍打声",
            "bgm_mood": "极低沉大提琴单音长拉，压迫渐起",
            "present": [c1_name, c2_name],
        },
        {
            "shot_number": 2,
            "duration_sec": 4.0,
            "shot_size": "特写",
            "camera_angle": "俯视 35 度",
            "camera_movement": "固定微呼吸",
            "visual_focus": "茶水细流注入裂口青瓷盖碗，建立主角克制试探与道具锚点",
            "storyboard_script_prompt": f"{c1_name}稳稳提壶倒茶，水线细长落入裂口青瓷盏，蒸汽模糊了背景里{c2_name}绷紧的指节。",
            "frame_zh": f"电影微距特写，一只布满老茧的手稳稳提壶倒茶，细长热茶注入带细微冰裂纹的青瓷盖碗，背景虚化可见对方略微收缩的袖口",
            "frame_en": f"macro close-up of calloused hand pouring hot tea in a thin steady stream into cracked late Ming celadon lidded teacup, delicate rising steam, blurred dark sleeve behind",
            "end_en": f"steam curling thickly over the cracked celadon teacup rim as the teapot tilts back out of frame",
            "i2v_zh": "热茶细流持续稳定注入杯中激起细微涟漪，白雾缓缓升腾模糊前景，镜头极轻微呼吸感。",
            "i2v_en": "steady thin stream of hot tea pouring with tiny ripples, delicate white steam curling upward across the lens, subtle handheld breathing motion",
            "speaker_name": c1_name,
            "dialogue_line": "老兄押了十趟漕，就没听出昨晚那批箱子落水时，沉得比往年急了些？",
            "voice_direction": "平缓、克制、句尾微顿",
            "narration": "",
            "sfx": "细微清脆的注水声 + 远处闷雷般冰裂回响",
            "bgm_mood": "古琴低弦极轻拨动一声",
            "present": [c1_name],
        },
        {
            "shot_number": 3,
            "duration_sec": 3.5,
            "shot_size": "手部特写",
            "camera_angle": "平视微仰",
            "camera_movement": "极慢横移",
            "visual_focus": "杯盖斜压杯沿暗号投放（草蛇灰线核心动作）",
            "storyboard_script_prompt": f"{c2_name}指尖沾着残茶，极轻地将青瓷杯盖斜压在杯沿边缘，眼神却不敢抬起。",
            "frame_zh": f"戏剧性手部特写，骨节分明的武官手指轻压青瓷盖碗边缘，桌面残留水光映着暗淡炉火，浅景深",
            "frame_en": f"dramatic close-up of weathered officer fingers subtly sliding and tilting a celadon teacup lid half over the rim as a secret warning sign, warm brazier glint on wet wood table",
            "end_en": f"celadon teacup lid resting ominously askew on the rim, fingers withdrawing into dark indigo sleeve shadow",
            "i2v_zh": "手指缓慢推过杯盖停在杯沿，停留半秒后克制缩回暗处，炉火在湿木桌面上闪烁冷暖光。",
            "i2v_en": "fingers slowly slide the porcelain lid slightly askew on the cup rim, pause half a beat, then withdraw into shadow, flickering practical light on damp timber",
            "speaker_name": c2_name,
            "dialogue_line": "听声儿做不得数。早些画押回去，别在风口里耗着。",
            "voice_direction": "嗓音低哑、刻意避开对方视线",
            "narration": "",
            "sfx": "极清脆一声瓷盖摩擦轻响",
            "bgm_mood": "弦乐停顿半拍，制造真空紧张",
            "present": [c2_name],
        },
        {
            "shot_number": 4,
            "duration_sec": 3.0,
            "shot_size": "超特写",
            "camera_angle": "荷兰角微倾 8 度",
            "camera_movement": "急推 + 光爆闪切",
            "visual_focus": "劣炭爆星一闪，照亮袖口西域朱砂微痕（鸿沟爆发瞬间）",
            "storyboard_script_prompt": "泥炭炉火星骤然爆裂，跃起红光照亮右袖口内沿晕开的暗红紫油光朱砂，视觉上形成唯一正红焦点！",
            "frame_zh": f"极具冲击力的微距特写，炉火跃起的琥珀色火星照亮玄青粗布右袖口内沿一抹泛紫油光的西域朱砂印泥污痕，四周陷入浓重冷墨蓝暗影",
            "frame_en": f"shock macro insert shot with subtle dutch angle, sudden flare of amber charcoal sparks illuminating a tiny smear of deep purplish-crimson Western cinnabar ink paste inside a dark charcoal-indigo cotton cuff, deep slate shadow surrounding, sole crimson focal point",
            "end_en": f"sparks dying back down, leaving the crimson cinnabar smear gleaming ominously in dim red ember glow",
            "i2v_zh": "炭火火星突然炸飞掠过前景虚焦区，强暖光骤亮一瞬间定格袖口红痕，随即迅速回暗。",
            "i2v_en": "sudden burst of glowing orange charcoal sparks flying across out-of-focus foreground, sharp lighting flare revealing the crimson cuff stain for one tense second, swift camera push-in",
            "speaker_name": "",
            "dialogue_line": "",
            "voice_direction": "无台词，纯视觉重击",
            "narration": "",
            "sfx": "劣炭噼啪爆星锐响 + 低频心跳重击咚的一声",
            "bgm_mood": "弦乐急促拉高至刺耳泛音后骤收",
            "present": [c2_name],
        },
        {
            "shot_number": 5,
            "duration_sec": 4.5,
            "shot_size": "近景",
            "camera_angle": "过肩反打",
            "camera_movement": "缓慢拉近至眼神",
            "visual_focus": "主角错位顿悟后的冷笑摊牌，价值电荷由信任跌入裂痕",
            "storyboard_script_prompt": f"过{c2_name}肩膀看向{c1_name}，烟气散开后{c1_name}冷冷抬眼，嘴角浮起一抹极淡寒意，暗处手指死死抓紧衣襟。",
            "frame_zh": f"电影过肩近景反打，穿过前景深色肩影与缭绕青烟，焦点锁定{c1_name}半明半暗的冷峻面庞，眼神骤然锐利冷嘲",
            "frame_en": f"over-the-shoulder close-up shot past dark blurred foreground shoulder and curling smoke, sharp focus on {c1['visual_anchor_en']}, half-lit face shifting from calm to cold piercing realization, dramatic chiaroscuro",
            "end_en": f"tight close-up on {c1['visual_anchor_en']} eyes locking steadily ahead with cold restrained anger",
            "i2v_zh": "镜头极其克制地缓慢推向眼睛，一层薄炭烟飘过脸颊，嘴角极其细微地勾起一分冷意。",
            "i2v_en": "very slow tense dolly push toward his eyes as thin charcoal smoke drifts across his cheek, the faintest cold smirk forming, rock-steady dramatic tension",
            "speaker_name": c1_name,
            "dialogue_line": "土朱碰水便散，唯有贵人袖口那种西域朱砂，连江风都吹不淡呢。",
            "voice_direction": "冷淡克制，‘西域朱砂’四字微重音",
            "narration": "",
            "sfx": "木桌被手指暗暗抓紧的细微木纹吱响",
            "bgm_mood": "冷冽单音萧声切入",
            "present": [c1_name, c2_name],
        },
        {
            "shot_number": 6,
            "duration_sec": 4.0,
            "shot_size": "中景剪影",
            "camera_angle": "低机位仰拍",
            "camera_movement": "缓拉留白 + 切黑悬念卡点",
            "visual_focus": "集尾悬念卡点：旧友掀帘走入风雪，冷月切开半张侧脸丢下威胁",
            "storyboard_script_prompt": f"{c2_name}掀开蓝布帘半步踏入冷月雪夜，回眸冷视屋内的{c1_name}，形成极强冰蓝与昏暖对撞，随后帘幕落下。",
            "frame_zh": f"高张力集尾悬念镜头，{c2_name}掀开厚蓝布帘站于风雪门槛处，冷月把半张侧脸切得如刀削一般，身后是无边结冰运河与远方火把",
            "frame_en": f"dramatic cliffhanger medium shot from low angle, {c2['visual_anchor_en']} parting the thick indigo curtain at the snowy doorway, cold moonlight slicing half his face in razor chiaroscuro, frozen canal and distant torches behind",
            "end_en": f"heavy indigo curtain dropping shut across frame, tiny dying orange ember falling in darkness",
            "i2v_zh": "风雪倒灌掀起披风下摆，人物微回首说完台词后沉肩步入黑夜，门帘猛地垂落遮挡画面。",
            "i2v_en": "snow and cold wind billowing coat hem inward, stoic turn of the head, stepping back into dark night as the heavy curtain falls shut across the lens",
            "speaker_name": c2_name,
            "dialogue_line": "三更鼓响前，先问问自己那笔老娘的田产账，还经不经得起翻。",
            "voice_direction": "极低沉威胁，不带多余情绪",
            "narration": "",
            "sfx": "狂风骤起 + 门帘重坠闷响 + 三更远处一声铜鼓余音",
            "bgm_mood": "重低音铜鼓轰鸣骤断切黑",
            "present": [c2_name],
        },
    ]

    grid_prompt_zh = (
        f"{style_zh}，4 格电影连贯分镜故事板总览图（2x2 网格排版，纤细黑框分隔，无任何文字字幕和气泡）："
        f"格1（左上）风雪中掀开{loc_name}门帘望见暖黄炉火与对峙两人；"
        f"格2（右上）热茶注入裂口青瓷盖碗微距特写与轻压杯盖暗号；"
        f"格3（左下）炉火火星爆裂骤亮右袖口一抹暗红西域朱砂超特写；"
        f"格4（右下）低机位风雪门槛回眸冷视的集尾剪影悬念。"
        f"全四格画风、人物服饰与冷靛蓝/琥珀光影高度一致。"
    )
    grid_prompt_en = (
        f"{style_en}, 4-panel sequential cinematic storyboard grid sheet (2x2 layout, thin clean black gutters, no text, no captions, no speech bubbles): "
        f"Panel 1 (top-left): wide view entering {loc_anchor}, warm brazier vs cold snow mist, two men in standoff; "
        f"Panel 2 (top-right): macro close-up pouring hot tea into cracked celadon lidded teacup with fingers sliding lid askew; "
        f"Panel 3 (bottom-left): sudden burst of charcoal sparks lighting a deep crimson cinnabar smear on dark sleeve cuff; "
        f"Panel 4 (bottom-right): low-angle cliffhanger silhouette turning back at the snowy doorway. "
        f"Strict visual consistency across all 4 panels featuring {c1['visual_anchor_en']} and {c2['visual_anchor_en']}."
    )

    return {
        "novel_prose": novel_prose,
        "screenplay_text": screenplay,
        "comic_drama_title": scene.get("title", "封河夜茶肆试探"),
        "opening_hook_3s": "冷蓝暴雪与暖黄劣炭炉的剧烈光影对冲，一秒穿过门帘切入双人无声对峙，配冰裂低频音效。",
        "cliffhanger_ending": f"{c2_name}撩帘踏入寒雾丢下‘三更鼓响前’的冷话，门帘重坠切黑，远方一声铜鼓余音炸响。",
        "storyboard_grid_prompt": {
            "panel_count": 4,
            "grid_prompt_zh": grid_prompt_zh,
            "grid_prompt_en": grid_prompt_en,
            "negative_prompt": neg + ", text, subtitle, panel number, label",
        },
        "shots": shots_raw,
    }


def _step7_critics(ctx: dict[str, Any]) -> dict[str, Any]:
    prose = ctx.get("novel_prose", "")
    has_cinnabar = "朱砂" in prose or "红墨" in prose
    return {
        "critics": [
            {
                "critic_name": "结构与节奏评委（麦基学派）",
                "dimension": "structure",
                "score": 9,
                "verdict": "价值电荷由表面互信清晰翻转为隐秘裂痕，中段火星爆星形成了标准的鸿沟转折。",
                "issues": [
                    {
                        "excerpt": "话音未落，走廊灯管骤然暗了一瞬" if "灯管" in prose else "正待接话，炉膛里一块劣炭猛然噼啪爆出火星",
                        "problem": "环境扰动来得略快，前一句的沉默压迫感还可以多拉半拍。",
                        "fix_suggestion": "在火星爆裂前补一句极短的动作留白（如两人同时听见帘外一滴融雪坠地），让爆发更有弹力。",
                    }
                ],
            },
            {
                "critic_name": "人物与 OOC 评委（巴赫金学派）",
                "dimension": "ooc",
                "score": 9,
                "verdict": "严格守住了内聚焦视角，没有偷泄对手的内心潜台词，对话克制且各带防御目的。",
                "issues": [],
            },
            {
                "critic_name": "考据与红线评委（冰山学派）",
                "dimension": "research",
                "score": 9 if has_cinnabar else 7,
                "verdict": "器物与感官细节克制精准，未出现现代词汇穿帮或百科式科普。",
                "issues": [
                    {
                        "excerpt": "寻常县衙封条用的土朱碰水便散" if "土朱" in prose else "打孔纸带",
                        "problem": "此处微略偏向解释口吻，可进一步删减为纯粹视觉/触感判断。",
                        "fix_suggestion": "改成更短促的感官直觉判断，把‘土朱’细节留在冰山水面之下。",
                    }
                ],
            },
            {
                "critic_name": "修辞与去 AI 味评委",
                "dimension": "anti_slop",
                "score": 8,
                "verdict": "整体白描干练、无翻译腔；仅有两处偏常见电影形容词可再收紧。",
                "issues": [
                    {
                        "excerpt": "冷月切开的脸" if "冷月切开" in prose else "声调冷得像刀背擦过玻璃",
                        "problem": "比喻略显熟套，建议换成更贴合角色身份的器物意象。",
                        "fix_suggestion": "改用账房/译电员自身熟悉的触感词（如‘被月色劈开一半的白边’）。",
                    }
                ],
            },
        ]
    }


def _step7_patch(ctx: dict[str, Any]) -> dict[str, Any]:
    prose = ctx.get("novel_prose", "")
    patched = prose
    patched = patched.replace(
        "正待接话，炉膛里一块劣炭猛然噼啪爆出火星",
        "屋里静了一瞬，只听见帘角一滴融雪坠进灰盘，紧接着炉膛里一块劣炭噼啪爆出火星",
    )
    patched = patched.replace(
        "寻常县衙封条用的土朱碰水便散，绝不会在冷暗里泛出那样的紫油光。",
        "那绝不是县衙封条的糙红——暗处竟冷冷渗出一点油润的紫光。",
    )
    patched = patched.replace(
        "冷月切开的脸",
        "冷月削白了半边的侧脸",
    )
    patched = patched.replace(
        "声音轻得像刀背擦过玻璃",
        "声音轻得像钢笔尖划破潮纸",
    )
    if patched == prose:
        patched = prose + "\n\n窗外又落下一层薄霜，茶烟散尽，桌上只剩半截余温。"
    return {"novel_prose": patched}


def _step5_worldline_expand(ctx: dict[str, Any]) -> dict[str, Any]:
    start_order = int(ctx.get("start_order", 7))
    add_count = int(ctx.get("add_count", 4))
    pov_id = ctx.get("default_pov_id", "char_1")
    loc_id = ctx.get("default_loc_id", "loc_1")
    char_ids = ctx.get("char_ids") or [pov_id]
    cards = []
    for i in range(add_count):
        order = start_order + i
        strand = "B线" if i % 2 == 1 else "A线"
        cards.append(
            {
                "id": _uid(f"scene_{order}"),
                "discourse_order": order,
                "title": f"第 {order} 章 · 续章暗涌",
                "strand": strand,
                "location_asset_id": loc_id,
                "pov_character_id": char_ids[i % len(char_ids)],
                "participant_ids": char_ids[:2],
                "scene_tier": "S" if i == add_count - 1 else "A",
                "value_axis": "隐忍 ↔ 破局" if i % 2 == 0 else "互信 ↔ 反噬",
                "value_start": "+" if i % 2 == 0 else "-",
                "value_end": "-" if i % 2 == 0 else "+",
                "tension_score": min(10, 6 + (i % 4)),
                "duration_mode": "scene",
                "given_circumstances": f"承接上一卷余波，第 {order} 章在更高制度成本下展开新一次试探与反制。",
                "inciting_pressure": "关键物证或人员变动突然打破原本平衡。",
                "objective_summary": f"推进第 {order} 章主暗线交锋，为后续高潮蓄势。",
            }
        )
    return {"scene_cards": cards}


def _step7_novel_part1(ctx: dict[str, Any]) -> str:
    scene = ctx.get("scene") or {}
    loc_name = (ctx.get("location_asset") or {}).get("name") or "渡口旧茶肆"
    pov_name = ctx.get("pov_name") or "沈砚"
    return (
        f"天色沉下来时，{loc_name}外的潮气先一步爬上了窗框。灰白的雾一层层贴着水皮与栈桥往岸里漫，远处的汽笛声闷在湿冷的空气里，像是从铁皮筒深处滚出来。\n\n"
        f"{pov_name}把手里那件沾了泥星的旧外套折起一角，顺手搁在凳背上。案上摆着一只边缘发毛的旧账簿，纸页因受潮微微卷翘，翻动时带出一股混着机油、煤炭烟气与陈纸霉点的味道。门帘外头偶尔有人挑担经过，脚步声踩碎地上的薄水洼，又迅速被风声抹平。\n\n"
        f"“这账，不是这么个算法。”他没有抬头，只用指甲背轻轻叩了叩纸角那行压得极深的复写印记。这一带的老规矩他再清楚不过——凡是经由两个人以上签押的底单，真正见不得光的地方，从来不在抹掉的那一行字里，而藏在字迹旁多出来的一道折痕与时间差里。\n\n"
        f"窗棂轻轻颤了一下。炉火将熄未熄，屋里的光影被压成冷青与暗橘两截。他起身去拨了拨炭灰，火星跃起半瞬，把墙上那张泛黄的值班表照得格外刺眼——那上头恰好漏掉了昨夜交接最紧要的一刻钟。\n\n"
        f"（本段为示例引擎长篇第 1 段铺陈：完整展示环境气候、空间光影、器物气味、时代群像背景与入戏冲突，待第 2 段承接爆发。）"
    )


def _step7_novel_part2(ctx: dict[str, Any]) -> str:
    scene = ctx.get("scene") or {}
    pov_name = ctx.get("pov_name") or "沈砚"
    return (
        f"门轴发出一声发涩的轻响，冷风顺着缝隙直灌进来，吹得桌面那几页散纸哗啦翻动。\n\n"
        f"对面坐下的人没有立刻脱帽，只把掌心烤在微温的杯壁上。两个人隔着一尺半的木桌沉默对视，谁也没有先去碰那份摊开的清单。{pov_name}听见自己胸腔里那阵细微却固执的鼓点——七年来他习惯了凡事算尽成色、先留三分退路，可此刻他忽然明白，对方衣袖边那一点看似不起眼的痕迹，已经把两个人的退路一并堵死了。\n\n"
        f"“外头风紧，”对方终于开了口，声音平得听不出波澜，“今夜这笔数，早些画押对谁都体面。”\n\n"
        f"{pov_name}垂下目光，缓缓合拢账簿。手指在硬纸封皮上停了两息，忽而极轻地笑了一声：“体面？那您先说说，这页纸背面渗出来的印油，是哪个柜房才有的成色？”\n\n"
        f"屋内瞬间静下来，只剩檐角一滴凝水坠进灰盆，发出清脆的嘀嗒声。对面那人握着茶杯的指节骤然收白，原本温吞的眼神在暗处冷了半寸。这一刻，「{scene.get('title', '本章')}」所系的那根脆弱信任彻底绷断——而真正的风暴，才刚刚敲响外面的三更鼓。"
    )


def _step7_novel_part3(ctx: dict[str, Any]) -> str:
    return (
        "夜色更深，风把门帘掀得猎猎作响。远处的灯塔光柱每隔七秒扫过屋脊，短暂照亮桌角那枚静静躺着的旧印章，又迅速把它吞回深蓝的阴影里。\n\n"
        "他将底单贴身收好，在跨出门槛前最后回头看了一眼那张凌乱却余温尚存的木桌——从明天早晨第一声钟响开始，所有装作不知情的人，都必须重新面对这本被翻开的旧账了。"
    )


def _step7_novel_expand(ctx: dict[str, Any]) -> str:
    base = (ctx.get("existing_prose") or "").strip()
    focus = ctx.get("focus", "full")
    focus_note = {
        "environment": "环境与空间光影（补足气候湿度、光线层次、声音纵深与周围群像活动）",
        "objects": "器物与行业背景（补足材质磨损、操作流程、气味触感与年代制度细节）",
        "psychology": "心理层次与潜台词（拉长动作停顿、记忆回响与内心权衡折返）",
        "full": "全面丰满（环境氛围 + 器物背景 + 心理暗流）",
    }.get(focus, "全面丰满")
    extra = (
        f"\n\n空气里的寒意比方才又重了些。隔着半掩的门缝，能听见走廊尽头铁皮暖水壶盖碰响的细微动静，还有谁压低嗓音咳嗽了两声。灯光昏黄而低矮，把人物肩背上的旧褶皱和桌面陈年的油漆裂纹一并托了出来。"
        f"他下意识用指腹摩挲着那处熟悉的毛刺，指尖触到的是粗糙却真实的年代肌理——这一瞬的停顿没有说出口，却比任何直白的表态都沉甸甸地坠进了人心底。"
        f"\n\n（示例引擎已完成「{focus_note}」深度扩写；接入真实模型后会融合全部考据卷宗重写扩充。）"
    )
    return base + extra


def _step7_continuity_extract(ctx: dict[str, Any]) -> dict[str, Any]:
    scene = ctx.get("scene") or {}
    chars = ctx.get("characters") or []
    foreshadowing = ctx.get("foreshadowing") or []
    order = int(scene.get("discourse_order", 1))
    scene_id = str(scene.get("id", ""))
    states = []
    for c in chars[:3]:
        states.append(
            {
                "scene_id": scene_id,
                "chapter_order": order,
                "character_id": c.get("id", ""),
                "character_name": c.get("name", ""),
                "location": scene.get("title", "本章主场景"),
                "physical_status": "状态完好，袖口带微霜与炭灰",
                "emotional_state": "克制警觉，试探未歇",
                "stance_changes": "对同行者防备加重",
                "inventory": ["关键底单" if c == chars[0] else "旧印泥盒"],
                "note": f"自第 {order} 章「{scene.get('title', '')}」自动提取的状态快照。",
            }
        )
    fs_updates = []
    for fs in foreshadowing:
        if fs.get("status") != "paid_off":
            payoff_sid = fs.get("payoff_scene_id", "")
            if payoff_sid and payoff_sid == scene_id:
                fs_updates.append({"id": fs.get("id"), "status": "paid_off", "payoff_note": f"第 {order} 章完成回收呼应。"})
            elif fs.get("plant_scene_id") != scene_id:
                fs_updates.append({"id": fs.get("id"), "status": "reinforced", "payoff_note": f"第 {order} 章再度点出相关线索。"})
            break
    return {"character_states": states, "foreshadowing_updates": fs_updates}


def _step7_style_analyze(ctx: dict[str, Any]) -> dict[str, Any]:
    sample = (ctx.get("sample_text") or "").strip()
    title = (ctx.get("sample_title") or "用户样章").strip()
    metrics = ctx.get("metrics") or {}
    avg_len = float(metrics.get("avg_sentence_len", 22))
    dial_ratio = int(metrics.get("dialogue_ratio_pct", 35))
    rhythm = max(15, min(90, int(avg_len * 2.2)))
    return {
        "preset_id": "era_vernacular" if dial_ratio >= 28 else "iceberg_literary",
        "sentence_rhythm": rhythm,
        "sensory_density": 78,
        "dialogue_ratio": max(15, min(85, dial_ratio)),
        "environment_depth": 82,
        "object_texture": 80,
        "era_atmosphere": 76,
        "psychology_depth": 70,
        "imitation_summary": f"已解析《{title}》语感：句均约 {avg_len:.1f} 字，对白占比约 {dial_ratio}%，重感官白描与动作留白。",
        "imitation_rules": [
            "开篇先落环境光线、声响与器物温度，再推入人物对话。",
            "情绪变化优先通过手部小动作与停顿显现，避免直白心理总结。",
            "保持长短句交错，关键转折处用短句冷切收束。",
        ],
        "preferred_motifs": ["冷暖光影对冲", "器物磨损细节", "半句话潜台词"],
        "banned_phrases": ["心中五味杂陈", "眼神中闪过一丝", "空气仿佛凝固了"],
        "style_anchor_excerpt": sample[:260],
    }


def _step7_selection_rewrite(ctx: dict[str, Any]) -> str:
    selected = (ctx.get("selected_text") or "").strip()
    mode = (ctx.get("mode") or "custom").strip()
    instruction = (ctx.get("instruction") or "").strip()
    if not selected:
        return selected
    if mode == "environment":
        return f"湿冷的空气贴着木棂与砖缝渗进来，灯影在桌面晃出细碎的波纹。{selected}"
    if mode == "objects":
        return f"{selected}——那件旧物边缘磨出的暗包浆在昏灯下泛着温润而陈旧的光，带着常年摩挲留下的微凉触感。"
    if mode == "psychology":
        return f"他指节在袖口里悄然蜷紧，面上却稳着声色未动。{selected}，那一瞬的停顿替他说尽了没敢吐口的半句。"
    if mode == "anti_slop":
        cleaned = selected
        for bad, good in (
            ("心中五味杂陈", "喉头像是堵了团湿棉"),
            ("空气仿佛凝固了", "屋里静得只剩炉炭炸出一声轻响"),
            ("眼神中闪过一丝", "眼底掠过极淡的一点"),
            ("嘴角勾起一抹", "嘴角微不可察地扯了扯"),
        ):
            cleaned = cleaned.replace(bad, good)
        return cleaned if cleaned != selected else f"{cleaned}（已做去套话白描精修）"
    suffix = f"（依指令「{instruction}」微调）" if instruction else ""
    return f"{selected}{suffix}"


def _step7_anti_slop_clean(ctx: dict[str, Any]) -> str:
    prose = ctx.get("novel_prose") or ""
    replacements = {
        "心中五味杂陈": "喉间微微发紧，一时竟没接上话",
        "五味杂陈": "说不清的闷涩",
        "眼神中闪过一丝": "眼底掠过一点极淡的",
        "闪过一丝": "掠过一抹极淡的",
        "空气仿佛凝固了": "屋里骤然安静下来，只剩灯花爆了一声轻响",
        "嘴角勾起一抹": "嘴角极轻地扯了一瞬",
        "仿佛在诉说着": "无声地摊开着",
        "不由自主地": "几乎没过脑子便",
        "深深地吸了一口气": "把气息压到胸口最深处",
        "倒吸一口凉气": "后颈发紧地屏住了呼吸",
        "某种意义上": "",
        "值得注意的是": "",
        "总的来说": "",
        "与此同时": "几乎同一刻",
        "时间仿佛静止了": "那几息被拉得格外漫长",
        "内心掀起了惊涛骇浪": "指尖在桌沿下死死抵住了木纹",
        "声音低沉而富有磁性": "嗓音压得很低，带着哑意",
        "冷笑一声": "从鼻腔里极轻地哼了一声",
        "微微一愣": "手指顿了半拍",
        "缓缓开口": "隔了两息才开口",
    }
    cleaned = prose
    for bad, good in replacements.items():
        if bad in cleaned:
            cleaned = cleaned.replace(bad, good)
    for leak in ctx.get("former_name_leaks") or []:
        old_n = leak.get("old_name")
        new_n = leak.get("canonical_name")
        if old_n and new_n and old_n in cleaned:
            cleaned = cleaned.replace(old_n, new_n)
    return cleaned
