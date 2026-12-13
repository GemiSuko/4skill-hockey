# ==========================================
# キャラクター＆スキル定義データベース
# 新キャラを追加する場合は CHARACTERS 辞書に追記するだけでOKです
# ==========================================

CREST_COLORS = {
    "defense": (70, 160, 255),
    "muscle": (255, 95, 95),
    "impact": (255, 165, 50),
    "speed": (70, 230, 210),
    "heal": (95, 225, 125),
}

CHARACTERS = {
    # ------------------------------------------
    # 1. ジャイアント (defense)
    # ------------------------------------------
    "Giant": {
        "name": "ジャイアント",
        "en_name": "Giant",
        "crest": "defense",
        "concept": "巨大化能力で敵の攻撃をはじく",
        "skills": {
            "basic": {
                "name": "defense",
                "cd": 5.0,
                "desc": "4s間《defense》(巨大化4倍＆ST消費半減) / Great Giant×2追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "defense", "type": "size_mult", "val": 4.0, "dur": 4.0},
                            {"id": "defense", "type": "st_cost_mult", "val": 0.5, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("Giant", "sp1"), ("Giant", "sp1")],
            },
            "sp1": {
                "name": "Great Giant",
                "cd": 5.0,
                "desc": "4s間《Great Giant》(巨大化＆ST消費0＆ST削り+5) / defense, Energy追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "Great Giant", "type": "size_mult", "val": 4.0, "dur": 4.0},
                            {"id": "Great Giant", "type": "no_st_cost", "val": True, "dur": 4.0},
                            {"id": "Great Giant", "type": "extra_st_dmg", "val": 5.0, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("Giant", "basic"), ("Giant", "sp2")],
            },
            "sp2": {
                "name": "Giant Energy",
                "cd": 5.0,
                "desc": "3s間《Giant Energy》(巨大化)＆3s硬直後、ST30回復",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 3.0,
                        "buffs": [
                            {"id": "Giant Energy", "type": "size_mult", "val": 4.0, "dur": 3.0},
                        ],
                    },
                    {
                        "delay": 3.0,
                        "instant": {"recover_st": 30.0},
                    },
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 2. そーちょー (defense)
    # ------------------------------------------
    "Socho": {
        "name": "そーちょー",
        "en_name": "Socho",
        "crest": "defense",
        "concept": "五条悟",
        "skills": {
            "basic": {
                "name": "defense",
                "cd": 5.0,
                "desc": "4s間《defense》(バリア4倍＆ST消費半減) / defense＋A or C追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "defense", "type": "barrier_mult", "val": 4.0, "dur": 4.0},
                            {"id": "defense", "type": "st_cost_mult", "val": 0.5, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("Socho", "basic")],
                "add_random_one_of": [("Socho", "sp1"), ("Socho", "sp2")],
            },
            "sp1": {
                "name": "Command A",
                "cd": 2.0,
                "desc": "ボールを遠ざける方向へ変更＆2s硬直",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 2.0,
                        "instant": {"ball_redirect": "away"},
                    }
                ],
                "add_cards": [],
            },
            "sp2": {
                "name": "Command C",
                "cd": 2.0,
                "desc": "ボールを近づける方向へ変更＆2s硬直",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 2.0,
                        "instant": {"ball_redirect": "toward"},
                    }
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 3. M.P.Sweeper (muscle)
    # ------------------------------------------
    "MPSweeper": {
        "name": "M.P.Sweeper",
        "en_name": "M.P.Sweeper",
        "crest": "muscle",
        "concept": "高火力と圧倒的なスタミナ削りで敵を掃除する",
        "skills": {
            "basic": {
                "name": "Muscle",
                "cd": 5.0,
                "desc": "4s間《Muscle》(ATK+20＆ST削り+5) / Overdrive追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "Muscle", "type": "atk_add", "val": 20, "dur": 4.0},
                            {"id": "Muscle", "type": "extra_st_dmg", "val": 5.0, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("MPSweeper", "sp1")],
            },
            "sp1": {
                "name": "Overdrive",
                "cd": 5.0,
                "desc": "ST10消費、4s間《Overdrive》(ATK+30＆ST削り+20) / Muscle×2, Clean Me追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"consume_st": 10.0},
                        "buffs": [
                            {"id": "Overdrive", "type": "atk_add", "val": 30, "dur": 4.0},
                            {"id": "Overdrive", "type": "extra_st_dmg", "val": 20.0, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("MPSweeper", "basic"), ("MPSweeper", "basic"), ("MPSweeper", "sp2")],
            },
            "sp2": {
                "name": "Clean Me",
                "cd": 3.0,
                "usable_while_broken": True,
                "desc": "Break中可：1s硬直後、Break＆全デバフ解除",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 1.0,
                    },
                    {
                        "delay": 1.0,
                        "instant": {"cure_break": True, "cleanse_debuffs": True},
                    },
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 4. Hercules Jr. (muscle)
    # ------------------------------------------
    "HerculesJr": {
        "name": "Hercules Jr.",
        "en_name": "Hercules Jr.",
        "crest": "muscle",
        "concept": "高火力と圧倒的なフィジカルで敵を粉砕する",
        "skills": {
            "basic": {
                "name": "Muscle",
                "cd": 5.0,
                "desc": "4s間《Muscle》(ATK+20＆ST削り+5) / Muscle, Build Up追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "Muscle", "type": "atk_add", "val": 20, "dur": 4.0},
                            {"id": "Muscle", "type": "extra_st_dmg", "val": 5.0, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("HerculesJr", "basic"), ("HerculesJr", "sp1")],
            },
            "sp1": {
                "name": "Build Up",
                "cd": 12.0,
                "desc": "7s硬直後、90s間《Build Up》(ATK+10＆ST削り+3) / 保持中ドローで変化",
                "on_draw_transform": {
                    "if_has_buff": "Build Up",
                    "to": ("HerculesJr", "sp2"),
                },
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 7.0,
                    },
                    {
                        "delay": 7.0,
                        "buffs": [
                            {"id": "Build Up", "type": "atk_add", "val": 10, "dur": 90.0},
                            {"id": "Build Up", "type": "extra_st_dmg", "val": 3.0, "dur": 90.0},
                        ],
                    },
                ],
                "add_cards": [],
            },
            "sp2": {
                "name": "Quick Run",
                "treat_as": "sp1",
                "cd": 1.0,
                "usable_while_broken": True,
                "desc": "Build Up扱い / Break中可：解除＋ST10回復＋1s間《Quick Run》(速度2倍)",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"cure_break": True, "recover_st": 10.0},
                        "buffs": [
                            {"id": "Quick Run", "type": "speed_mult", "val": 2.0, "dur": 1.0},
                        ],
                    }
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 5. ゲイル (speed)
    # ------------------------------------------
    "Gale": {
        "name": "ゲイル",
        "en_name": "Gale",
        "crest": "speed",
        "concept": "無尽蔵のスタミナと超機動でフィールド全域を支配する",
        "skills": {
            "basic": {
                "name": "Speed",
                "cd": 5.0,
                "usable_while_broken": True,
                "desc": "Break中可：解除＋ST30回復＋4s間《Speed》(速度1.5倍)",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"cure_break": True, "recover_st": 30.0},
                        "buffs": [
                            {"id": "Speed", "type": "speed_mult", "val": 1.5, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("Gale", "sp1"), ("Gale", "sp2")],
            },
            "sp1": {
                "name": "Tailwind",
                "cd": 5.0,
                "desc": "10s間《Tailwind》(速度1.5倍＆ST自然回復5倍) / Speed×2追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "Tailwind", "type": "speed_mult", "val": 1.5, "dur": 10.0},
                            {"id": "Tailwind", "type": "st_regen_mult", "val": 5.0, "dur": 10.0},
                        ],
                    }
                ],
                "add_cards": [("Gale", "basic"), ("Gale", "basic")],
            },
            "sp2": {
                "name": "Second Wind",
                "cd": 1.0,
                "usable_while_broken": True,
                "desc": "Break中可：解除＋ST30回復（消滅）",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"cure_break": True, "recover_st": 30.0},
                    }
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 6. ボルト (speed)
    # ------------------------------------------
    "Volt": {
        "name": "ボルト",
        "en_name": "Volt",
        "crest": "speed",
        "concept": "ラリーを続けるほど加速し、相手のスタミナを奪う",
        "skills": {
            "basic": {
                "name": "Speed",
                "cd": 5.0,
                "usable_while_broken": True,
                "desc": "Break中可：解除＋ST30回復＋4s間《Speed》(速度1.5倍)",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"cure_break": True, "recover_st": 30.0},
                        "buffs": [
                            {"id": "Speed", "type": "speed_mult", "val": 1.5, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("Volt", "basic"), ("Volt", "sp1")],
            },
            "sp1": {
                "name": "Accel Edge",
                "cd": 5.0,
                "usable_while_broken": True,
                "desc": "Break中可：1s硬直後、解除＆8s間《Accel Edge》(速度1.5倍＆打球ST+10＆不屈)",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 1.0,
                    },
                    {
                        "delay": 1.0,
                        "instant": {"cure_break": True},
                        "buffs": [
                            {"id": "Accel Edge", "type": "speed_mult", "val": 1.5, "dur": 8.0},
                            {"id": "Accel Edge", "type": "on_hit_st_gain", "val": 10.0, "dur": 8.0},
                            {"id": "Accel Edge", "type": "no_break", "val": True, "dur": 8.0},
                        ],
                    },
                ],
                "add_cards": [("Volt", "basic"), ("Volt", "sp2")],
            },
            "sp2": {
                "name": "Inazuma Step",
                "cd": 1.0,
                "desc": "2s間《Inazuma Step》(ST削り+8)（消滅）",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {"id": "Inazuma Step", "type": "extra_st_dmg", "val": 8.0, "dur": 2.0},
                        ],
                    }
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 7. プリースト (heal)
    # ------------------------------------------
    "Priest": {
        "name": "プリースト",
        "en_name": "Priest",
        "crest": "heal",
        "concept": "余計な小細工なし、純粋な即時大回復で城を守り抜く王道ヒーラー",
        "skills": {
            "basic": {
                "name": "Heal",
                "cd": 5.0,
                "desc": "城HPを30回復 / High Heal×2追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"heal_hp": 30},
                    }
                ],
                "add_cards": [("Priest", "sp1"), ("Priest", "sp1")],
            },
            "sp1": {
                "name": "High Heal",
                "cd": 5.0,
                "desc": "城HPを50回復 / Heal, Quick Heal追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"heal_hp": 50},
                    }
                ],
                "add_cards": [("Priest", "basic"), ("Priest", "sp2")],
            },
            "sp2": {
                "name": "Quick Heal",
                "cd": 1.0,
                "desc": "城HP20回復＆ST20回復（消滅）",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"heal_hp": 20, "recover_st": 20.0},
                    }
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 8. ドルイド (heal)
    # ------------------------------------------
    "Druid": {
        "name": "ドルイド",
        "en_name": "Druid",
        "crest": "heal",
        "concept": "継続回復（リジェネ）とピンチ時の底力で粘り勝つ不屈の癒やし手",
        "skills": {
            "basic": {
                "name": "Heal",
                "cd": 5.0,
                "desc": "城HP30回復 / Heal＋Regen or Last Stand追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {"heal_hp": 30},
                    }
                ],
                "add_cards": [("Druid", "basic")],
                "add_random_one_of": [("Druid", "sp1"), ("Druid", "sp2")],
            },
            "sp1": {
                "name": "Regeneration",
                "cd": 7.0,
                "desc": "2s硬直後、8s間《Regeneration》(城HP毎秒7回復＆ST回復2倍) / Heal追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 2.0,
                    },
                    {
                        "delay": 2.0,
                        "buffs": [
                            {"id": "Regeneration", "type": "hp_regen_per_sec", "val": 7.0, "dur": 8.0},
                            {"id": "Regeneration", "type": "st_regen_mult", "val": 2.0, "dur": 8.0},
                        ],
                    },
                ],
                "add_cards": [("Druid", "basic")],
            },
            "sp2": {
                "name": "Last Stand",
                "cd": 3.0,
                "desc": "2s硬直後、城HP30回復(HP60以下なら60回復)（消滅）",
                "phases": [
                    {
                        "delay": 0.0,
                        "stun": 2.0,
                    },
                    {
                        "delay": 2.0,
                        "instant": {"heal_hp": 30, "heal_hp_low": 60, "low_hp_threshold": 60},
                    },
                ],
                "add_cards": [],
            },
        },
    },
    # ------------------------------------------
    # 9. ヴァンガード (impact)
    # ------------------------------------------
    "Vanguard": {
        "name": "ヴァンガード",
        "en_name": "Vanguard",
        "crest": "impact",
        "concept": "最前線で強烈な突進パンチを連打し、ピンチも1ミリから切り返す王道エース",
        "skills": {
            "basic": {
                "name": "Impact",
                "cd": 5.0,
                "desc": "4s間《Rush》(突進パンチ＆1打ATK+20・球速1.5倍・硬直1s) / Ace Drive×2追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {
                                "id": "Impact",
                                "type": "impact_mode",
                                "val": {
                                    "dur": 0.35,
                                    "speed_mult": 3.0,
                                    "ball_speed_mult": 1.5,
                                    "bonus_atk": 20,
                                    "return_dur": 1.0,
                                },
                                "dur": 4.0,
                            },
                        ],
                    }
                ],
                "add_cards": [("Vanguard", "sp1"), ("Vanguard", "sp1")],
            },
            "sp1": {
                "name": "Ace Drive",
                "cd": 5.0,
                "desc": "4s間《Rush》＋ST消費0.3倍(1打ATK+20・球速1.5倍・硬直1s) / Impact, Return Shot追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {
                                "id": "Ace Drive",
                                "type": "impact_mode",
                                "val": {
                                    "dur": 0.35,
                                    "speed_mult": 3.0,
                                    "ball_speed_mult": 1.5,
                                    "bonus_atk": 20,
                                    "return_dur": 1.0,
                                },
                                "dur": 4.0,
                            },
                            {"id": "Ace Drive", "type": "st_cost_mult", "val": 0.3, "dur": 4.0},
                        ],
                    }
                ],
                "add_cards": [("Vanguard", "basic"), ("Vanguard", "sp2")],
            },
            "sp2": {
                "name": "Return Shot",
                "cd": 2.0,
                "usable_while_broken": True,
                "desc": "Break中可：Break解除＋単発突進パンチ(ST消費0・1打ATK+20・球速1.5倍・硬直0.5s)（消滅）",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {
                            "cure_break": True,
                            "impact_dash": {
                                "dur": 0.35,
                                "speed_mult": 3.2,
                                "ball_speed_mult": 1.5,
                                "bonus_atk": 20,
                                "return_dur": 0.5,
                                "no_st_cost": True,
                            },
                        },
                    }
                ],
                "add_cards": [],
            },
        },
    },

    # ------------------------------------------
    # 10. アザミ (impact)
    # ------------------------------------------
    "Azami": {
        "name": "アザミ",
        "en_name": "Azami",
        "crest": "impact",
        "concept": "残HP割合ダメージで相手の城を一気に刈り取る毒舌の剣士",
        "skills": {
            "basic": {
                "name": "Impact",
                "cd": 5.0,
                "desc": "4s間《Rush》(突進パンチ＆1打ATK+20・球速1.5倍・硬直1s) / Impact, Keigi Issen追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {
                                "id": "Impact",
                                "type": "impact_mode",
                                "val": {
                                    "dur": 0.35,
                                    "speed_mult": 3.0,
                                    "ball_speed_mult": 1.5,
                                    "bonus_atk": 20,
                                    "return_dur": 1.0,
                                },
                                "dur": 4.0,
                            },
                        ],
                    }
                ],
                "add_cards": [("Azami", "basic"), ("Azami", "sp1")],
            },
            "sp1": {
                "name": "Keigi Issen",
                "cd": 5.0,
                "desc": "4s間《Rush》(最初の1打のみ追加ダメ=相手残HPの33%※Smash外、以降ATK+20・硬直1s) / Impact, Nizaki追加",
                "phases": [
                    {
                        "delay": 0.0,
                        "buffs": [
                            {
                                "id": "Keigi Issen",
                                "type": "impact_mode",
                                "val": {
                                    "dur": 0.35,
                                    "speed_mult": 3.0,
                                    "ball_speed_mult": 1.5,
                                    "bonus_atk": 20,
                                    "hp_pct_dmg": 0.33,
                                    "hp_pct_once": True,
                                    "hp_pct_bonus_atk": 0,
                                    "return_dur": 1.0,
                                },
                                "dur": 4.0,
                            },
                        ],
                    }
                ],
                "add_cards": [("Azami", "basic"), ("Azami", "sp2")],
            },
            "sp2": {
                "name": "Keigi Nizaki",
                "cd": 2.0,
                "usable_while_broken": True,
                "desc": "Break中可：Break解除＋単発突進パンチ(ST消費0・1打ATK+20・球速1.5倍・硬直0.5s)（消滅）",
                "phases": [
                    {
                        "delay": 0.0,
                        "instant": {
                            "cure_break": True,
                            "impact_dash": {
                                "dur": 0.35,
                                "speed_mult": 3.2,
                                "ball_speed_mult": 1.5,
                                "bonus_atk": 20,
                                "return_dur": 0.5,
                                "no_st_cost": True,
                            },
                        },
                    }
                ],
                "add_cards": [],
            },
        },
    },
}

# 初期3キャラ編成（テスト用）
CHARACTER_ORDER = ["Giant", "Socho", "MPSweeper", "HerculesJr", "Vanguard", "Azami", "Gale", "Volt", "Priest", "Druid"]
DEFAULT_TEAM_1P = ["Giant", "MPSweeper", "Vanguard"]
DEFAULT_TEAM_2P = ["Azami", "MPSweeper", "Priest"]