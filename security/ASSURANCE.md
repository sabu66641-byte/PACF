# Security Assurance

**状態：** Python参照実装向けのCI保証は存在します。native sanitizerはnative C/C++プロジェクトができるまでpendingです。

## 現在のCIゲート

- Python 3.11 / 3.12 / 3.13での回帰・negative test。
- Python development diagnostics、debug allocator、faulthandler。
- Atherisによるbounded coverage-guided fuzz smokeとnightly fuzzing。
- CodeQL security-extended、Bandit。
- dependency vulnerability auditとCycloneDX SBOM。
- 固定source epochでの二重build比較、checksum、trusted main/tag buildのSigstore keyless signing。
- native C/C++が追加された場合にASan/UBSanと別buildのTSanを有効化。

## 重要な境界

- Python testはPython参照実装の検証であり、native pointer、ABI、DMA、driver、OS permissionの検証ではありません。
- native sourceがない場合のsanitizer jobはpending/skippedであり、成功とは数えません。
- fuzzingは有界の入力探索であり、全入力の安全性を証明しません。
- SBOMは構成要素の一覧であり、それ自体は安全性証明ではありません。
- 同一runnerでの再現性は初期ゲートであり、独立builder間の再現性とrelease consumer側の署名検証は追加課題です。
- host-backed identity/capability enforcement、device/ABI integration、deployment fault injection、独立security reviewは未完了です。

## native runtime追加時の必須ゲート

C/C++ host adapterを追加する場合、debug buildでASan+UBSan、別buildでTSanを実行します。境界parser/ABI decoderは副作用のないfuzz targetとしてlibFuzzerまたはAFL++に公開し、length、overflow、alignment、ownership、lifetime、call-orderをnegative testします。Pythonのdebug allocatorをnative sanitizerの代わりにしてはいけません。

## Release規則

Security Core、host adapter、boundary parser、権限、package buildに影響する変更は、該当するblocking CIを通過するまでmainに統合しません。実機統合を行っていない機能を実機検証済みと主張しません。
