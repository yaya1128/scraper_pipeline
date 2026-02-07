# -*- coding: utf-8 -*-
# 每站一组 API：list_parser, detail_parser, detail_fetcher, normalize
# 由 registry 通过 sites.parsers.get_parsers(site_id) 获取，不在此导出
# 可选: from sites import get_parsers
from .parsers import get_parsers

__all__ = ["get_parsers"]
