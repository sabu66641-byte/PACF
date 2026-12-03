# PACF Compute Foundation — Compute Core

**位置づけ：PACFの主目的・計算の本体。** Compute Coreは、必要な計算だけを正しく実行し、再計算・データ移動・待ち時間・同期・資源競合を含む全体コストを抑えることを目指します。Trust FoundationはSecurityとAuto Recoveryを独立して担当し、Intelligence Foundation / AICは計算計画の改善を提案します。Causal Foundationは因果依存関係とImpact Radiusを担当します。

このディレクトリには説明だけでなく、Compute Coreの実行可能なPython参照実装を置きます。設計上の未実装機能を、コードがあるかのように扱ってはいけません。

## 実装レイアウト

```text
compute/
├── pyproject.toml
├── README.md
├── src/pacf_core/
│   ├── contracts.py   # 計算契約・入力バージョン・資源予算
│   ├── execution.py   # EXACT基準経路・協調キャンセル・期限チェック・テレメトリ
│   ├── measurements.py# 実測カウンターのhost adapter契約
│   ├── benchmark.py   # 出力同値性・時間・Python割当量の比較
│   ├── cnf.py         # 保存出力照合・CNF再利用判定・proof整合性検査
│   ├── stores.py      # SQLite永続Result Store参照実装
│   ├── locality.py    # Resident Compute Cell・データ移動推定
│   └── placement.py   # 総コスト評価・同時実行枠・配置候補選択
└── tests/
    └── test_core.py  # Compute Core回帰テスト
```

## 優先度と実装根拠

PACFの中心目的に対する直接効果、後続機能の依存関係、誤判定時の損失を基準に、以下を先に実装します。

| 優先度 | 機能 | 理由 |
|---|---|---|
| 最優先 | CNFの保守的な再利用判定 | 不要な計算を省くPACFの中核。誤った再利用は正しさを壊すためfail-closedが必須 |
| 最優先 | 総コスト評価と資源制約 | 計算時間だけ速くても、転送・同期・待ち時間・電力で全体が悪化する可能性がある |
| 高 | Causal Foundationとの連携 | 検証済みImpact RadiusとRecompute Frontierを利用し、再計算範囲を保守的に決める |
| 高 | Resident Compute Cell / Movement Budget | 不要なデータ移動を減らすが、転送コストも明示して配置を比較する |
| 高 | 協調キャンセル・期限 | 古い/不要な計算が資源を占有し続けることを防ぐ。基準実行経路の制御契約にもなる |

## 全体原則

1. **計算が主役。** 不要な計算・再計算・データ移動をなくすことを目指します。
2. **正しさはハード制約。** 性能や学習報酬のために、タスクの意味・所有権・結果鮮度を黙って変えません。
3. **省略には証拠が必要。** キャッシュヒット、時刻の近さ、予測値だけでは計算を省略しません。
4. **不明なら保守的に。** 依存履歴・データ所在・結果の来歴を確認できなければ、再計算または安全な停止へ戻します。
5. **全体コストで判断。** 計算、転送、同期、待ち時間、競合、メモリ圧力、計画オーバーヘッドを比較します。エネルギーは時間と混ぜず、独立した制約・指標として扱います。
6. **データ移動は必要最小限。** データの近くで計算することを優先しますが、移動後に計算した方が全体コストが小さい場合は禁止しません。
7. **異種資源は論理的に扱う。** CPU・GPU・アクセラレータの役割は固定しません。物理バックエンドの前に、再現可能な論理モデルで検証します。
8. **基準経路を残す。** 最適化が不明・失敗・期限切れなら、EXACT基準計算に戻すか安全に停止します。
9. **改善は可逆的に。** AICの学習結果は提案です。独立した検証なしに本番経路を書き換えません。

## 共通インターフェースとの接続

Compute Coreは共通の `interface/protocol/` パッケージを通じて、AICが将来利用する構造化テレメトリを出力します。`BaselineExecutor` に `TelemetrySink` を渡すと、成功・失敗・キャンセル・期限超過を含むイベントを出力します。現在測定できない転送量・ピークメモリ・エネルギーは推測せず、unknownとして別扱いします。v1.0 TelemetryEventへ出力するのは既存の標準フィールドで、拡張コスト内訳はExecutionResult.measurementsに保持します。テレメトリの出力失敗は計算結果や失敗原因を上書きしません。

## 実装済み基礎

### Computation Contract

`contracts.py`はタスク意味バージョン、入力ID/バージョン、出力スキーマ、正確性クラス、資源上限を不変データとして扱います。`ResourceBudget`は計算時間、総経過時間、メモリ、転送量、同時実行上限、任意のエネルギー上限を表現します。これらは契約fingerprintに含まれます。

### CNF — Computational Necessity Field

`cnf.py`は既存結果を再利用できるか検査します。タスク意味、契約fingerprint、全入力バージョン、有効期限に加え、シリアライズ済み出力bytesのSHA-256ダイジェストをproof recordに結び付けます。

再利用時には、**実際のserialized output bytesを渡し、そのダイジェストがResultRecordと一致すること**が必要です。メタデータだけを渡した再利用は拒否し、`EXECUTE_EXACT`へ戻します。`InMemoryResultStore`は件数上限に加え、1件あたり16 MiB・全体256 MiBの既定バイト上限、重複IDの拒否、保存時と読み出し時のダイジェスト照合を備えます。`SQLiteResultStore`は標準ライブラリSQLiteを使い、トランザクションによる追記専用保存、件数・出力バイト・メタデータバイト上限、再起動後の読み出し、読み出し時の出力ダイジェスト検証を提供します。どちらも容量超過時に既存結果を自動削除しません。

**SQLite永続化は信頼性の証明ではありません。** DBファイルは署名・暗号化・認証済みprovenanceを持たず、ホストのファイル権限やバックアップ管理も別途必要です。Proof digestもローカル整合性レコードであり、署名や形式証明ではありません。信頼されたchecker、署名付き来歴、独立した検証基盤は未実装です。

### Causal Foundation handoff

Causal dependency graphs, impact-radius analysis, versioned change events, and recompute-frontier planning are owned by the independent [Causal Foundation](../causal/README.md). Compute Core consumes validated results through explicit interfaces; unverified causal hypotheses are never correctness proofs.

### Stationary Data Architecture — Resident Compute Cell / Movement Budget

`locality.py`は`ResidentComputeCell`内にあるデータの正確なversionと容量を記述し、必要入力をターゲット資源に移動するbyte数・推定時間・移動元を計算します。正確なversionのローカルコピーは移動ゼロとして扱います。所在が不明な入力や経路がない入力を、無料で利用可能とはみなしません。

`placement.py`の`select_resource()`はこのlocality estimateを受け取り、計算・転送・同期・競合・queue wait・メモリ圧力・planning overheadを含む総時間で候補を比較します。資源の稼働枠、契約上の並列度上限、計算/総時間/転送/メモリ/エネルギーのhard limitも確認します。エネルギー値が必須なのに測定値がない候補は除外します。

これは配置判断用の静的参照モデルです。実データの転送、resident cacheの更新/eviction、DMA、coherence、物理GPU配置はまだ実行しません。transfer linkの帯域/latencyは外部の測定値として与える必要があります。

### Baseline Executor / Cooperative Cancellation

`execution.py`は`EXACT`専用の基準実行経路に協調キャンセルと単調時計ベースのdeadlineを追加します。契約の`max_compute_seconds`と`max_total_seconds`のうち短い方が実行期限になります。呼び出し側からより短いdeadlineが渡された場合は、その期限も優先します。

長時間処理は`execute_cooperative()`に`ExecutionContext`を受け取り、安全な地点で`checkpoint()`を呼ぶ必要があります。**任意のPython関数を強制終了させる機能ではありません。** 協調checkpointを呼ばないblocking処理は途中停止できず、終了後に期限超過が検出されます。強制キャンセルは将来の隔離されたhost/runtime adapterで実装する必要があります。


### 測定・ベンチマーク基盤

`MeasurementProvider`はhost/backendが実際に観測したcompute time、transfer bytes、queue wait、peak memory、energyに加え、synchronization、contention、memory pressure、planning、PACF active/idle overheadを返すための差し込み契約です。未対応・取得失敗の値は`None`のまま扱い、計算結果には影響させません。既定のPython経路はハードウェアカウンターを捏造しません。

`BenchmarkHarness`は同じ入力条件でreferenceとcandidateを反復実行し、毎回シリアライズ出力のSHA-256を照合してから時間を比較します。cold-start、median、p95、process CPU time、任意のPython割当ピークを記録します。Python割当量はプロセス全体やGPUメモリの代替ではありません。idle floorは空関数呼び出しの計測値であり、OS上のPACF常駐idle footprintとは区別します。

## Intelligence Foundation / Trust Foundationとの関係

1. Trust Foundationが要求境界とホスト由来の権限を検証します。
2. Compute Coreが契約を検証し、CNF・Causal Foundationから渡された検証済み影響情報・locality・資源コストから計画を選びます。
3. AICは候補を提案できますが、Compute Coreの契約制約と独立した安全シールドを越えられません。
4. Compute Coreが実行し、結果の鮮度・完全性・来歴確認を経て公開します。
5. 不明・期限切れ・不正な計画はEXACT基準経路または安全停止へ戻します。

## 実行とテスト

```bash
cd compute
python -m pip install --no-deps -e ../interface/protocol
python -m pip install -e .
python -m compileall -q src tests
python -X faulthandler -m unittest discover -s tests -v
```

Python 3.11以上、標準ライブラリのみで動作します。現在の範囲は単一プロセスの参照実装です。分散実行・物理デバイス制御・永続結果ストア・production host adapterは対象外です。
