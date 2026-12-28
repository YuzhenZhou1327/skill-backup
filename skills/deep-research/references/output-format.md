# Parallel Search Output Format

## JSON Schema

```json
{
  "queries": ["query1", "query2", "query3"],
  "engine_status": {
    "ddgs": true,
    "baidu": true,
    "bing_cn": true,
    "so360": true,
    "arxiv": true
  },
  "redistributions": [
    {
      "failed_engine": "baidu",
      "query": "query2",
      "reassigned_to": "ddgs"
    }
  ],
  "results": [
    {
      "query": "query1",
      "engine": "ddgs",
      "items": [
        {
          "title": "...",
          "url": "https://...",
          "snippet": "...",
          "rank": 1
        }
      ]
    }
  ],
  "dedup_removed": 3,
  "total_results": 24,
  "took_seconds": 4.2
}
```

## Field Descriptions

| Field | Description |
|-------|-------------|
| `queries` | All search queries submitted |
| `engine_status` | Which engines responded successfully |
| `redistributions` | Which queries were moved from dead engines to live ones |
| `results[].items` | Search results per query per engine |
| `dedup_removed` | Number of duplicate URLs removed |
| `total_results` | Total unique results across all queries and engines |
| `took_seconds` | Wall-clock time for the parallel search phase |

## DSH 适配说明

- 搜索引擎来自随 skill 提供的 my-websearch 后端：`ddgs`、`baidu`、`bing_cn`、`bing_int`、`so360`、`yahoo`；`arxiv` 由本脚本直接查询。已移除旧文档中不存在的 `brave`。
- `engine_status` 中值为 `false` 的引擎不会参与本轮分配；`alive_engines` 列出实际存活并参与分配的引擎。
- 默认是 `adaptive` 模式；`sequential` 模式没有 `redistributions` 字段。失败的查询结果会带 `error` 字段。
- `--news` 模式只使用 `ddgs`；结果条目沿用 `title`、`url`、`snippet` 字段。
