# 幾何学模様生成バトル

『パソコン力バトルだ！！』第5章に掲載した作品画像と生成コードです。

| 作者 | 作品 | 画像 | 生成コード |
| --- | --- | --- | --- |
| 一之瀬 | マンデルブロ集合 | [PNG](images/ichinose_output.png) | [C++](code/ichinose.cpp) |
| 鮎 | ゼンマイ | [PNG](images/ayu_output.png) | [Python](code/ayu.py) |
| Gemini | Harmonia Universalis | [PNG](images/gemini_output.png) | [Python](code/gemini.py) |
| taisa | リズム | [PNG](images/taisa_output.png) | [Python](code/taisa.py) |

## 実行方法

一之瀬のコードには C++ コンパイラと OpenCV 4 が必要です。以下の例では `output.png` を生成します。

```sh
c++ -O2 -std=c++17 code/ichinose.cpp -o ichinose $(pkg-config --cflags --libs opencv4)
./ichinose
```

鮎、Gemini、taisa のコードには Python、NumPy、OpenCV が必要です。鮎のコードは `97164.png` を生成します。Gemini のコードは既定で 4096 × 4096 ピクセルの `geometric_pattern.png` を生成します。taisa のコードは `code/output/sketch.png` に保存し、画像ウィンドウを開きます。

```sh
python3 -m pip install numpy opencv-python
python3 code/ayu.py
python3 code/gemini.py
python3 code/taisa.py
```
