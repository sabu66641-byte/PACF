# PACF Security Core

**位置づけ：Compute Coreを守る不可欠な基盤。** PACFの主目的は計算最適化であり、Security Coreは計算の入力、権限、実行境界、結果、保存データ、復旧を保護します。セキュリティを性能のために無効化することはありませんが、PACF自体をセキュリティ製品として定義し直すものでもありません。

## 構成

\`\`\`text
security/
├── README.md             # Security Coreの役割・境界・不変条件
├── THREAT_MODEL.md       # 資産、脅威、信頼仮定、残余リスク
├── ASSURANCE.md          # CI、negative tests、fuzz、SAST、SBOM、署名、sanitizer
├── POLICY.md             # 情報分類・秘密情報の扱い
├── RECOVERY.md           # artifact integrity・復旧・self-healing
├── pyproject.toml        # Security Core Python reference package
├── src/pacf_security/    # Security Coreの境界プリミティブ
├── tests/                # Security Core専用テスト
└── python/pacf-guard/    # 既存の任意・実験的な防御/研究参照パッケージ
\`\`\`

\`pacf_security\` はホスト連携前の境界参照実装です。\`pacf_guard\` は既存の実験パッケージで、完全なSecurity Coreや本番認証機構ではありません。両方をproduction-readyと扱ってはいけません。

## 信頼境界と権限

ホストOS/runtimeがプロセス識別、メモリ分離、ユーザー権限、デバイスアクセス、特権操作の最終権限を保持します。PACFはこれを置き換えず、ホストから与えられた限定的な権限を検証・仲介します。

| 領域 | 信頼上の扱い | 権限 |
|---|---|---|
| Application / task producer | 入力・task metadataは未信頼 | 計算を要求できるが権限は付与できない |
| Compute Core | 契約に従う最適化ロジック | 有効な計画を選べるが認可は変更できない |
| Security Core | セキュリティ上重要な検証境界 | 検証、ホスト証拠に基づく認可、拒否、fence、audit |
| Host adapter | 狭い権限を持つ個別実装 | ホストから明示的に与えられた範囲のみ |
| Host OS/runtime | 最終権限者 | identity、process、memory、device、permissionを強制 |

アプリケーションは \`authenticated=true\`、\`is_admin=true\`、\`trusted=true\`、独自capabilityなどを送って自分を認証・認可できません。権限は実際の呼び出し元プロセス/セッションに結びついた信頼できるホストアダプターから取得します。

## 保護対象となる処理順序

1. 長さ・形式・nestingの上限を適用します。
2. version、schema、operation ID、resource referenceを検証します。
3. ホスト連携から実際のcaller identityを取得します。
4. operation・resource・scope・expiryが一致するcapabilityを確認します。
5. ownership、ABI/handle、状態遷移、resource budgetを検証します。
6. 登録済みのホスト許可アダプター経由で実行します。
7. 結果のschema、bounds、version、provenance、integrity、freshnessを検証します。
8. 契約上公開可能な結果だけを公開し、秘密を含まない限定的な監査記録を残します。

副作用は必要な検証・認可が終わる前に実行しません。未知のoperation、期限切れcapability、曖昧なauthority、未検証のpointer/handleは拒否します。

## 実装済みの境界プリミティブ

\`src/pacf_security/admission.py\` は、request envelopeの厳格なフィールド検証、アプリ側の自己申告権限フィールドの拒否、ホストIDプロバイダーからのcaller context取得、operationとresourceを完全一致させた期限付きgrant確認を実装します。

このコード自身はOS identityを認証しません。\`HostIdentityProvider\` は、実際のプロセス/セッションに証拠を結びつける信頼済みホスト実装で置き換える必要があります。単なるPythonオブジェクトを信頼することはできません。JSON parserでの重複key検出、各OSのhost adapter、driver/device/ABI境界は未実装です。

## 必須不変条件

- host OS/runtimeの権限が最終権限者です。
- request payloadはidentity・権限・trust rootを自己付与できません。
- placementやreplicationでcapability scopeを拡大しません。
- application由来のraw pointer、kernel address、DMA addressを権限や有効handleとして扱いません。
- 期限切れ・未検証・改ざん・古い結果をauthoritativeとして公開しません。
- anomaly scoreは証拠であり、単独で認可・破壊的操作・trust root変更の根拠になりません。
- 学習器とself-evolutionはtrust root、permission policy、独立validatorを変更できません。
- recoveryは独立した信頼元で完全性・来歴が検証されたartifactだけを昇格します。
- secretsとprivate user dataを通常のtelemetry/log/training dataに含めません。
- 不明・不一致・検証不能の場合は拒否するか、明示的に許可された安全なbaselineに戻します。

## 関連領域

- [THREAT_MODEL.md](THREAT_MODEL.md)：資産、攻撃/障害シナリオ、残余リスク。
- [ASSURANCE.md](ASSURANCE.md)：negative regression、fuzzing、SAST、依存監査、SBOM、再現可能build、署名、native sanitizer。
- [POLICY.md](POLICY.md)：public repositoryへの保存ルールとcredential lifecycle。
- [RECOVERY.md](RECOVERY.md)：artifact provenanceと安全な復旧。

## 実行とテスト

\`\`\`bash
cd security
python -m pip install -e .
python -m unittest discover -s tests -v

cd python/pacf-guard
python -m pip install -e .
python -m unittest discover -s tests -v
\`\`\`
