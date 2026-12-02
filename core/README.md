# PACF Compute Core

**位置づけ：PACFの主目的・計算の本体。** セキュリティは不可欠な基盤ですが、PACFの主目的は計算の必要性・計算量・データ移動・配置・精度・時間を最適化することです。

このディレクトリには説明文だけでなく、Compute CoreのPython実装を置きます。設計上の未実装機能を、コードがあるかのように扱ってはいけません。

## 実装レイアウト

\`\`\`text
core/
├── pyproject.toml
├── README.md
├── src/pacf_core/
│   ├── contracts.py   # 計算契約・入力バージョン・資源予算
│   ├── execution.py   # 最適化なしの基準実行経路
│   ├── cnf.py         # 計算必要性判定と再利用証明の検査
│   ├── causal.py      # 因果依存グラフと保守的な影響範囲
│   └── fabric.py      # 論理資源と配置候補選択
└── tests/             # Compute Core専用回帰テスト
\`\`\`

## PACFの全体原則

1. **計算が主役。** 計算を速くするだけでなく、不要な計算・再計算・データ移動をなくすことを目指します。
2. **正しさはハード制約。** 性能のためにタスクの意味、結果の正しさ、鮮度を黙って変えません。
3. **省略には根拠が必要。** キャッシュヒット、時刻の近さ、予測値だけでは計算省略の証明になりません。
4. **全体コストで判断。** 計算、転送、同期、メモリ、競合、復旧、PACF自身の負荷を測ります。
5. **データ移動は必要最小限。** データの近くで計算することを優先しますが、転送した方が全体コストが小さい場合は禁止しません。
6. **異種資源は論理的に扱う。** CPU・GPU・アクセラレータの役割は固定しません。最初は単一マシン上の論理ノードから検証します。
7. **基準経路を残す。** 最適化が不明・失敗・期限切れなら、基準計算に戻すか安全に停止します。
8. **改善は可逆的に。** 学習や自己進化は候補を提案するだけで、独立した検証なしに本番経路を書き換えません。

## 計算契約と実行の流れ

\`ComputationContract\` はタスクID、意味バージョン、入力IDとバージョン、出力スキーマ、正確性クラス、資源上限、有効期限を保持します。入力はID順の不変タプルに正規化し、契約fingerprintを計算します。

1. Security Coreが入力境界とホスト由来の権限を確認します。
2. Compute Coreが契約を検証します。
3. 既知の基準実行経路を残します。
4. 入力・依存バージョンを解決します。
5. CNFが安全な再利用を証明できるか確認します。証明できなければ計算します。
6. 実行資源と転送・メモリ予算を満たす候補を選びます。
7. 実行結果を契約に照らして検証し、鮮度・正当性を満たすものだけを公開します。
8. 測定結果を、将来の計画改善に使います。

## 実装済みの基礎機能

### Computation Contract

\`contracts.py\` はタスクの意味、入力バージョン、正確性クラス、資源上限を不変データとして扱います。入力IDの重複、制御文字、不正な資源上限、近似許可なしの近似指定を拒否します。\`BOUNDED_APPROXIMATION\` には明示的な誤差上限が必要です。

### Baseline Executor

\`execution.py\` は最適化を行わず、EXACT契約の処理を呼び出す基準経路です。最適化された結果の比較先を残すための最初の実装であり、まだ一般的な非同期スケジューラやOSアダプターではありません。

### CNF — Computational Necessity Field

\`cnf.py\` は \`EXECUTE_EXACT\` と \`REUSE_VALID_RESULT\` を扱います。再利用にはタスク意味バージョン、契約fingerprint、全入力バージョン、結果ID、有効期限を結びつけた \`ComputationEliminationProof\` が必要です。依存状態が不明、入力が変化、証明が不正または期限切れの場合は必ず基準計算へ戻します。

現段階のproofはローカル参照実装の整合性レコードであり、暗号署名や形式検証済みの数学的証明ではありません。本番では信頼できる結果ストアと独立したproof checkerへの結合が必要です。

### Causal Data Fabric

\`causal.py\` は「前提ノード → 影響を受けるノード」の有向非巡回グラフを保持し、変更されたノードから下流の影響範囲を計算します。未知ノードや依存履歴不足は「影響なし」と判断せず、全体再計算を要求します。ノード数・辺数を上限で制限します。

### Heterogeneous Compute Fabric

\`fabric.py\` は初期段階として、単一タスクを単一の論理資源に配置します。利用可能性、操作適合性、計算時間、メモリ、転送量のハード上限を確認した後、秒単位で比較可能な時間コストを最小化します。エネルギーは秒と足し合わせず、独立した測定値として保持します。複数GPU分散や物理デバイス実行を実装したものではありません。

## 以後実装する計算技術

- **CNF:** proofの永続化、失効、入力・依存の完全な由来確認、敵対的テスト。
- **Causal Data Fabric:** Impact Radius、Causal Compression、Recompute Frontier。過小評価より保守的な過大評価を優先。
- **Stationary Data Architecture:** Resident Compute Cell、Predictive Placement、Boundary Fusion、Movement Budget。転送込みの純利益を測定。
- **Essence Gate / Precision Intelligence:** EXACT・近似・暫定・助言の契約を守り、明示許可なしに精度を下げない。
- **CRP / TCF:** 暫定結果の検証・精密化と、公開時点の鮮度・期限を管理。
- **Precision Debt:** 誤差伝播を数学的に説明できない場合は再計算。
- **Dynamic Hierarchy / Floating Core:** coordinator役割を適応させるが、epoch/leaseで古いcoordinatorの公開を防ぐ。
- **Redundancy:** タスクのRPO/RTOに応じてcheckpoint、replica、failoverを選ぶ。単一マシン内の複数プロセスをホスト障害耐性とは呼ばない。
- **Health / Anomaly:** 決定的な不変条件チェックを先にし、EWMA/CUSUM/MAD等の統計値を認可判断に使わない。
- **Constrained Learning / Safe Self-Evolution:** 事前承認済みの可逆な選択だけを提案し、独立した安全シールドとrollbackを必須にする。

これらの後半機能は、すべてが実装済みという意味ではありません。現在のコードとテストで確認できる範囲だけを実装済みとします。

## Security Coreとの関係

Security CoreはCompute Coreの上位目的ではなく、要求の入口、資源アクセス、アダプター実行、結果公開、保存データ、復旧を保護する不可欠な横断基盤です。ホストOS/runtimeがプロセスID、メモリ分離、ユーザー権限、ドライバー・デバイスアクセスの最終権限を保持します。Compute Coreは権限を自分で付与できません。

詳細な境界と運用上の保証は [security/README.md](../security/README.md) と [security/ASSURANCE.md](../security/ASSURANCE.md) を参照してください。

## 実行とテスト

\`\`\`bash
cd core
python -m pip install -e .
python -m unittest discover -s tests -v
\`\`\`

初期コードはPython 3.11以上、標準ライブラリのみで動作します。現在の範囲は単一プロセス内の参照実装であり、分散実行・ネイティブABI・物理GPUアクセスは対象外です。
