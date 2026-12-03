# PACF Causal Foundation

**位置づけ：因果基盤。** Causal Data Fabricと因果推論の責務を集約します。PACFの主目的である計算量・データ移動量の削減を支援しますが、因果仮説だけで計算の省略や結果の正しさを許可しません。

## 現在の実装

- 有界の prerequisite → dependent DAG
- cycle rejection
- 推移的 Impact Radius
- versioned compare-and-swap change events
- topological Recompute Frontierとfirst-ready wave
- 未知ノード・古い履歴・不整合時のfull-recompute fallback

src/pacf_causal/fabric.py が現在のCausal Data Fabric参照実装です。Compute Coreから独立したパッケージとして配置し、依存関係の共有は上位のインターフェース契約を通じて行います。

## 因果推論の境界

Causal Inference、介入選択、反実仮想の因果評価は今後の拡張対象です。現在、独立した因果推論エンジンが実装済みという意味ではありません。AICやLLMが提案した因果関係は仮説として扱い、出所・観測範囲・バージョン・信頼度・検証状態を保持して独立検証する必要があります。検証されていない仮説は信頼済みDAGやCNFの証明に反映しません。

未知・古い・矛盾した依存履歴では安全側に全体再計算へ戻します。選択的再計算の同値性と実際の削減効果は、full-recompute oracleとの比較で確認する必要があります。

## Install and test

```bash
python -m pip install --no-deps -e .
python -m compileall -q src tests
python -X faulthandler -m unittest discover -s tests -v
```

Python 3.11+、標準ライブラリのみを使用します。
