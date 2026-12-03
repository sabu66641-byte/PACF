# PACF Common Interface & Integration Control

**位置づけ：四つの基盤を接続する共通層。** この層は第五の基盤ではありません。各基盤の責務や権限を奪わず、共通契約・メッセージ形式・統合制御・ホスト接続の境界を提供します。

## 構成

1. **protocol/** — バージョン付き共有データ契約、wire codec、schema、conformance vectors、telemetry。
2. **integration/** — 四基盤の公開インターフェースを組み合わせる薄いComposition Layer、同期ルーティング、host adapter契約。
3. **runtime/native/** — 将来のネイティブ境界実装に対するABI・隔離・sanitizer要件。現時点でネイティブRuntimeが実装済みという意味ではありません。

## 依存関係

```text
interface/protocol (shared leaf)
    ├── compute
    ├── intelligence
    ├── trust
    └── causal

interface/integration
    └── public contracts + injected host adapters
```

四基盤は互いの非公開実装パッケージを直接importしません。共有Protocolと注入されたportを通じて連携します。Integrationだけが四基盤の公開APIを組み合わせます。Integrationは計算方針、学習、認可、因果関係の真実を所有しません。

## 境界の原則

- Protocol v1.0のwire schemaと既存CoreId値は互換性維持のため変更しません。フォルダ構成の変更とwire identifierは別です。
- メッセージの構造検証は送信者認証ではありません。
- `PermissionTokenRef`はcredentialやbearer secretではありません。実際の認可はTrust Foundationとhost verifierが行います。
- AICの提案は未信頼入力です。実行前に独立した制約・正確性検証を通します。
- Causal Foundationの検証済み依存情報を使いますが、未検証仮説を計算省略の証明にしません。
- Runtime/hostは最終的なprocess identity、memory isolation、permission、device accessの権限を保持します。

詳細は [Shared Protocol](protocol/README.md)、[Integration Layer](integration/README.md)、[Native Runtime Requirements](runtime/native/README.md) を参照してください。
