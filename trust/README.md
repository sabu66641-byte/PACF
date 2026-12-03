# PACF Trust Foundation — Security + Auto Recovery

**位置づけ：信頼性基盤。** SecurityとAuto Recoveryを集約する、独立した保護・復旧基盤。 PACFの主目的は計算最適化です。Trust FoundationのSecurity機能は要求、権限、実行境界、結果、保存データ、学習モデルの来歴、復旧操作を保護します。セキュリティを性能のために無効化しませんが、PACFの主目的をセキュリティ製品へ変えるものでもありません。

## 構成

```text
trust/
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

## 四基盤の信頼境界

| Core / 領域 | 役割 | 権限境界 |
|---|---|---|
| Compute Foundation | 契約に沿った計算最適化 | 計画選択はできるが認可を変更できない |
| Intelligence Foundation (AIC) | 学習・計画候補 | 提案のみ。権限付与や復旧を実行できない |
| Trust Foundation | Security・Auto Recovery | 信頼済みホスト証拠に基づく範囲のみ |
| Causal Foundation | 因果DAG・Impact Radius・推論 | 検証済み依存関係を提供するが認可を変更しない |
| Host OS/runtime | 最終権限者 | identity、process、memory、device、permissionを強制 |

ホストOS/runtimeがプロセス識別、メモリ分離、ユーザー権限、デバイスアクセス、特権操作の最終権限を保持します。PACFはこれを置き換えず、ホストから与えられた限定的な権限を検証・仲介します。

アプリケーションは `authenticated=true`、`is_admin=true`、`trusted=true`、独自capabilityなどを送って自分を認証・認可できません。Intelligence FoundationのAICや学習モデルも同様に権限を自己付与できません。

## Auto Recovery

`pacf_security.recovery.RecoveryCoordinator` は有界な復旧状態遷移と復旧提案を管理します。fencing、ファイル復元、サービス再起動、artifact promotionなどの副作用は実行せず、独立したhost adapterによる認可とartifact検証を要求します。AICは助言・観測を提供できますが、復旧を認可できません。

## Intelligence Foundation / AICとの関係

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
- [Intelligence Foundation / AIC](../intelligence/README.md)：policy/replay/recovery proposalの実装境界。

## 実行とテスト

```bash
cd trust
python -m pip install --no-deps -e ../interface/protocol
python -m pip install --no-deps -e ../interface/protocol
python -m pip install -e .
python -m unittest discover -s tests -v

cd python/pacf-guard
python -m pip install -e .
python -m unittest discover -s tests -v
```
