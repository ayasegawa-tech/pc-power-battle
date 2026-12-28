# 鬼ごっこアルゴリズム対戦

**[本番全60試合のリプレイを観る](https://ayasegawa-tech.github.io/tag-battle/)**

正方形のフィールド上で、鬼と逃走者をそれぞれの戦略プログラムが操作するシミュレータです。

- [engine/](engine/) — 対戦のルール、状態、戦略用API
- [tournament/](tournament/) — 本番3人の提出戦略6本と学習済みモデル、大会設定・観戦ページ
- [visualizer/](visualizer/) — 個別試合のWebリプレイ

## セットアップ

このディレクトリで実行します。

```sh
conda env create -f environment.yml
conda activate tag-battle
```

## 本番大会を再実行

```sh
python serve_tournament.py --run-all
```

結果JSONと観戦用HTMLが `tournament/results/` に生成されます。
同じコマンドで途中から再開できます。順位表の表示とブラウザからの1試合ずつの進行は
[大会の手順](tournament/README.md)を参照してください。

## 個別対戦とリプレイ

```sh
python run_match.py --chaser tournament/submissions/ichinose_chaser.py \
  --runner tournament/submissions/taisa_runner.py --seed 0 --view
```

`--view` を省略すると、`logs/` に対戦ログを保存します。
[visualizer/index.html](visualizer/index.html) をブラウザで開き、JSONログをドラッグ＆ドロップして再生することもできます。
ayuの鬼戦略はモデルを相対パスで読み込むため、個別に試す場合は `tournament/submissions/` に移動して
`python ../../run_match.py --chaser ayu_chaser.py --runner taisa_runner.py --seed 0 --view` を実行します。

戦略は毎ターン `commander(chasers, runners, turn)` として呼ばれます。両チームの座標を受け取り、
`engine.move(id, x, y)` で担当個体の移動先を指定します。
`get_config()` でルールを参照し、`save_data()` と `load_data()` でターン間の状態を保持できます。
