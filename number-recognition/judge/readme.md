# 文字認識コードゴルフ

詳細は[ブログ記事](https://star-code.net/blog/digit-classification-golf)をご覧ください．

python を用います．`torch` とか `torchvision` とかが使える必要があります．

MNIST の学習，推論ともに企画の都合上，二値化したものに対して行います．

## model.py

モデルの定義です．3　層のシンプルなネットワークです．

## train.py

これを実行することで訓練を行うことができます．

`best_model.pth` が生成されます．

## evaluate.py

`best_model.pth` を生成した状態で，このプログラムに入力を行うと，各数字の確度が出力されます．

入力は 28 行 28 文字であり，それぞれの文字は `0` または `1` である必要があります．これが満たされていない場合の挙動は保証しません．

## mnist_to_binary_str.py

コマンドライン引数で 0 から 9 までのいずれかの数字を与えると，MNIST のデータ内からヒットした同じラベルのデータについて，28 行 28　文字の `0` と `1` からなる文字列に変換して標準出力に出力します．

[`examples/`](examples/) には、MNIST の訓練データからラベル 0〜9 ごとに最初に見つかった画像を 1 枚ずつ収録しています。各画像は画素値を 0〜1 に正規化した後、0.5 を超える画素を `1`、それ以外を `0` に変換し、28 行のテキストとして保存しています。

### MNIST サンプルの出典とライセンス

- 出典は Yann LeCun、Corinna Cortes、Christopher J. C. Burges の [The MNIST Database of Handwritten Digits](http://yann.lecun.com/exdb/mnist/) です。
- [Creative Commons 表示–継承 3.0（CC BY-SA 3.0）](https://creativecommons.org/licenses/by-sa/3.0/) に基づき、二値化とテキスト化を施したサンプルを同じライセンスで配布します。[MNIST のライセンス情報](https://keras.io/api/datasets/mnist/)

## train_gray.py

[Web サイト上に置くデモ](https://star-code.net/projects/digit-classification)用に，二値化せずに訓練を行います．

`best_model_gray.pth` が生成されます．

## convert_to_bin.py

`best_model_gray.pth` を生成した状態で，このプログラムを実行すると，`model_weights.bin` と `model_shapes.json` が生成されます．
