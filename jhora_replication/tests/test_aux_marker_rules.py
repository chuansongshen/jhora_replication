# -*- coding: utf-8 -*-
"""Arudha 宫中点例外与共同守护星规则回归。"""

from __future__ import annotations

import pytest

from jhora_replication import aux_markers


def test_bhava_arudha_exception_uses_equal_house_midpoint() -> None:
    lagna = 242.7728
    jupiter = (81.9691 + lagna) / 2.0

    markers = aux_markers._degree_bhava_arudhas(
        lagna,
        {"Jupiter": jupiter},
        nodes_in_arudhas=False,
    )

    assert markers["AL"] == pytest.approx(81.9691)


def test_bhava_arudha_exception_relocates_true_same_house_result() -> None:
    """真实落入本宫时才执行 JHora 的 270° 例外平移。"""
    markers = aux_markers._degree_bhava_arudhas(
        0.0,
        {"Mars": 0.0},
        nodes_in_arudhas=False,
    )

    assert markers["AL"] == pytest.approx(270.0)


def test_aquarius_colord_uses_reversed_rahu_advancement() -> None:
    longitudes = {
        "Lagna": 242.7,
        "Sun": 168.4,
        "Moon": 200.0,
        "Mars": 255.0,
        "Mercury": 158.0,
        "Jupiter": 155.0,
        "Venus": 190.0,
        "Saturn": 228.9,
        "Rahu": 139.48,
        "Ketu": 319.48,
    }

    lord = aux_markers._select_node_colord_lord(
        10,
        longitudes,
        houses_from_nodes_reversed=True,
    )

    assert lord == 6


def test_aquarius_colord_keeps_basic_self_occupancy_exception() -> None:
    longitudes = {
        "Lagna": 150.0,
        "Sun": 235.0,
        "Moon": 72.0,
        "Mars": 248.0,
        "Mercury": 225.0,
        "Jupiter": 75.0,
        "Venus": 290.0,
        "Saturn": 318.0,
        "Rahu": 42.0,
        "Ketu": 222.0,
    }

    lord = aux_markers._select_node_colord_lord(
        10,
        longitudes,
        houses_from_nodes_reversed=True,
    )

    assert lord == 7


def test_scorpio_colord_uses_reversed_ketu_advancement() -> None:
    longitudes = {
        "Lagna": 193.04,
        "Sun": 338.13,
        "Moon": 41.52,
        "Mars": 349.34,
        "Mercury": 64.28,
        "Jupiter": 346.51,
        "Venus": 95.57,
        "Saturn": 39.02,
        "Rahu": 156.44,
        "Ketu": 336.44,
    }

    assert (
        aux_markers._select_node_colord_lord(
            7,
            longitudes,
            houses_from_nodes_reversed=True,
        )
        == 8
    )
    assert (
        aux_markers._select_node_colord_lord(
            7,
            longitudes,
            houses_from_nodes_reversed=False,
        )
        == 2
    )


def test_colord_falls_back_to_traditional_lord_when_input_is_missing() -> None:
    longitudes = {
        "Lagna": 193.04,
        "Mars": 349.34,
        "Mercury": 64.28,
        "Jupiter": 346.51,
        "Venus": 95.57,
        "Saturn": 39.02,
        "Rahu": 156.44,
        "Ketu": 336.44,
    }

    assert (
        aux_markers._select_node_colord_lord(
            7,
            longitudes,
            houses_from_nodes_reversed=True,
        )
        == 2
    )
