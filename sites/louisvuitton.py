# -*- coding: utf-8 -*-
from bs4 import BeautifulSoup
from sites.base import parse_list_generic


def list_parser(raw: BeautifulSoup, config: dict):
    return parse_list_generic(raw, config)


def detail_parser(raw: BeautifulSoup, config: dict):
    return {}
