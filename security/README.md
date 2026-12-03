# PACF Security Core

**位置づけ：Compute CoreとAICを支える不可欠な信頼基盤。** PACFの主目的は計算最適化です。Security Coreは要求、権限、実行境界、結果、保存データ、学習モデルの来歴、復旧操作を保護します。セキュリティを性能のために無効化しませんが、PACFの主目的をセキュリティ製品へ変えるものでもありません。

## 構成

```text
security/
├── README.md
├── THREAT_MODEL.md
├── ASSURANCE.md
├── POLICY.md
├── RECOVERY.md
├── pyproject.toml
├── src/pacf_security/
├── tests/
└── python/pacf-guard/    # optional defensive/research reference package
```

`pacf_security` はホスト連携前の境界参照実装です。`pacf_guard` は既存の実験パッケージで、完全なSecurity Coreや本番認証機構ではありません。

## 三大Coreとの信頼境界

| Core / 領域 | 役割 | 権限境界 |
|---|---|---|
| Compute Core | 契約に沿った計算最適化 | 計画選択はできるが認可を変更できない |
| Adaptive Intelligence Core (AIC) | 学習・計画候補・復旧提案 | 提案のみ。権限付与、fencing、promotionを実行できない |
| Security Core | 検証、認可、拒否、fencing、監査 | 信頼済みホスト証拠に基づく範囲のみ |
| Host OS/runtime | 最終権限者 | identity、process、memory、device、permissionを強制 |

ホストOS/runtimeがプロセス識別、メモリ分離、ユーザー権限、デバイスアクセス、特権操作の最終権限を保持します。PACFはこれを置き換えず、ホストから与えられた限定的な権限を検証・仲介します。

アプリケーションは `authenticated=true`、`is_admin=true`、`trusted=true`、独自capabilityなどを送って自分を認証・認可できません。AICや学習モデルも同様に権限を自己付与できません。

## AICとの関係

AICのpolicy output、replay data、telemetry、recovery proposalはすべて未信頼入力として扱います。AICのdeterministic shieldは学習policyから独立させます。Security Coreはモデルartifactのprovenance/version、許可済みresource scope、復旧artifactの真正性・完全性・互換性・鮮度を独立して検証します。anomaly scoreだけで認可や破壊的操作を承認しません。

`pacf_security` はOS identityを自ら認証しません。`HostIdentityProvider` は実際のプロセス/セッションに証拠を結びつける信頼済みホスト実装で置き換える必要があります。単なるPythonオブジェクトを信頼境界として扱えません。

`PermissionTokenRef`はbearer secretを含まない参照値です。`HostPermissionVerifier`はホスト側の信頼鍵・発行者allowlist・失効情報を使用し、署名、audience/resource、scope、expiry、principal/sessionとの結合を検証するための差し込み契約です。`AdmissionController.admit_with_token()`は要求scopeと呼出主体を事前照合し、ホストVerifierが明示的に`True`を返した場合だけ次へ進みます。PACFには検証鍵・秘密鍵・本番用署名検証器を同梱していません。Verifier未設定、例外、拒否はfail-closedです。

## 必須不変条件

- host OS/runtimeの権限が最終権限者です。
- request payloadやAIC policyはidentity・権限・trust rootを自己付与できません。
- placementやreplicationでcapability scopeを拡大しません。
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
- [Adaptive Intelligence Core](../adaptive/README.md)：policy/replay/recovery proposalの実装境界。

## 実行とテスト

```bash
cd security
python -m pip install -e .
python -m unittest discover -s tests -v

cd python/pacf-guard
python -m pip install -e .
python -m unittest discover -s tests -v
```
