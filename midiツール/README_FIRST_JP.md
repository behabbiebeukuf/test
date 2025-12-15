# Game Song → MIDI (Simple GUI) かんたん起動版

## まず最初（初回だけ）
1) フォルダを展開（zipを右クリック → すべて展開）
2) **setup_v6.bat** をダブルクリックして実行  
   - ネット接続が必要です
   - 途中で止まったら、表示されたエラーをそのままコピペして送ってください

## いつも（2回目以降）
- **start_gui.bat** をダブルクリック

## よくあるエラー
### TorchCodec が必要 / torchcodec が無い
demucs（音源分離）が内部で torchaudio を使い、最近は torchcodec が必要になります。  
この版では setup_v6.bat が torchcodec も入れるので、まず setup_v6.bat を実行してください。



### TorchCodec / libtorchcodec が読み込めない（FFmpeg が無い）
エラー例:
- `RuntimeError: Could not load libtorchcodec ...`
- `ffmpeg : 用語 'ffmpeg' は...認識されません`

これは **FFmpeg の DLL(共有版)** が無いのが原因です。

おすすめ（誰でも動く形）:
1) FFmpeg の **full-shared** を入手して解凍（`ffmpeg-release-full-shared` など）
2) このツールのフォルダに `ffmpeg\bin` を作り、解凍した中の `bin` をそこへコピー  
   例: `game_song_to_midi_gui_simple_...\ffmpeg\bin\avcodec-*.dll` がある状態

※ v6/v7 には demucs 起動用のラッパーを入れてあり、`ffmpeg\bin` を自動で探して読み込みます。

## v7（和音対応）について
v7 は重くて環境依存が強いので、**Python 3.11** 推奨です。  
必要なら **setup_v7_py311.bat** を実行してから GUI で v7 を選んでください。


## MIDIが見つからないとき
- GUI画面の **Output MIDI** にパスが出ます。
- それでも迷うなら **Open output folder** を押してください。
- `drum_split` をONにした場合は `*_drums.mid` と `*_music.mid` も同じ場所に作られます。
