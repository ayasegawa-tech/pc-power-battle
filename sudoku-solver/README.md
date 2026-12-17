# 数独ソルバー対決

C++ で実装した数独ソルバーと、各参加者が作成した問題（各 10 問）のデータです。各自のソルバーで他参加者の問題（計 20 問）を解き、解答時間の短さを競いました。

## ファイル構成

- `solvers/` — 各参加者のソルバー（`ayu.cpp`, `ichinose.cpp`, `taisa.cpp`）
- `problems/` — 各参加者が作成した問題（`ayu/`, `ichinose/`, `taisa/` 配下に `01.txt`〜`10.txt`。本書の Q01〜Q10 に対応）

## 問題データの形式

- 9 行 × 9 文字のテキストファイルです。
- 数字は `1`〜`9`、空欄は `?` で表されています。

## コンパイル・実行例

```bash
g++ solvers/ichinose.cpp -o solver -O2 -std=c++20
./solver < problems/taisa/01.txt
```
