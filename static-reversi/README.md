# 静的リバーシ AI 対戦

8×8 の各マスに事前に割り当てた優先度マップに従い、置ける場所のうち最も優先度の高いマスに打ち続ける静的リバーシ AI の対戦データです。通常リバーシ（石が多い方が勝ち）と逆リバーシ（石が少ない方が勝ち）の 2 部門で対戦しました。

## Web 対戦リンク

作成した AI とブラウザ上で対戦できます。

- https://star-code.net/projects/reversi-static-ai

## ファイル一覧

| ファイル | プレイヤー | 部門 |
| --- | --- | --- |
| `ayu_normal.csv` | 鮎 | 通常 |
| `ayu_reverse.csv` | 鮎 | 逆 |
| `ichinose_normal.csv` | 一之瀬このみ | 通常 |
| `ichinose_reverse.csv` | 一之瀬このみ | 逆 |
| `taisa_normal.csv` | taisa | 通常 |
| `taisa_reverse.csv` | taisa | 逆 |

## データ形式

- 8 行 × 8 列の CSV です。
- 数値が大きいマスほど優先度が高くなります（値の範囲は参加者により `0`〜`63` または `1`〜`64`、初期配置の中央 4 マスは不問です）。
