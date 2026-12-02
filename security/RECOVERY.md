# Artifact Integrity and Safe Recovery

**状態：** 設計要件と一部参照コードのみ。production recovery controller、durable audit、host-backed trust storeは未実装です。

## Artifact provenance

各release runtime、module、execution plan、checkpoint、recovery artifactは、immutable version、exact-byte digest、source revision、dependency/schema version、platform/ABI、creation/expiry、signer、signature、revocation referenceを含むmanifestで識別します。checksum単体は、期待値が信頼できなければ真正性を保証しません。署名検証のtrust rootは別の保護された場所に置きます。

昇格・復旧前にmanifest schema、signature、digest、version、compatibility、revocation/anti-rollback、隔離下のbehavior testを検証します。検証不能なら昇格しません。

## Recovery state machine

\`HEALTHY → SUSPECT → FENCED → SNAPSHOTTED → VERIFYING → STAGING → TESTING → CANARY → PROMOTED\`

失敗または曖昧な結果は \`ROLLED_BACK\` または \`MANUAL_HOLD\` に移します。検知直後にpromotionしてはいけません。

1. version付きhealth eventまたは決定的なinvariant failureを検証します。
2. 対象componentのauthoritative publicationをfenceします。
3. replica/checkpointのepoch、dependency versions、schema、freshness、integrity、provenanceを検査します。
4. 秘密・private dataを除いた必要最小限の診断情報を保全します。
5. 独立した信頼元からartifactを取得し、署名・digest・versionを検証します。
6. 現行保護領域を直接上書きせず、隔離されたstagingへ復元します。
7. schema、dependency、invariant、health testを資源上限付きで実行します。
8. 可能な場合は限定したcanaryを行い、正常時だけpromotionします。
9. 前のknown-good versionをrollback用に保持します。
10. retriesは上限を設け、証拠が不明ならmanual reviewへ移します。

## Hard prohibitions

- Task、telemetry、model output、failed componentから任意shell commandやexecutableを受け取って実行しません。
- host permissionを拡大したり、trust root、signing key、validator、access controlを自己変更しません。
- 一般的な修復手段としてuser dataを破壊的に削除しません。
- integrity、authenticity、compatibility、freshnessを確認できないartifactを復元しません。
- 無限retry/restartをしません。
- anomaly scoreだけで破壊的操作を承認しません。

RedundancyはRPO/RTOとfailure-domain assumptionsに従います。同じhost内の複数processはhost全体の故障を保護しません。Self-healingは無制限な自己改変ではなく、検証可能で可逆な復旧です。
