---
name: prd-writer
description: Writes, drafts, or restructures a PRD (要件定義書 / プロダクト要求仕様書) in Japanese using a fixed 12-section template — summary, background/problem, goals & success metrics, stakeholders, timeline & scope, system overview, requirements, user scenarios, screen mockups, prerequisites/constraints, open issues, Q&A log. MUST trigger on any request to produce a PRD, including phrasings like "PRDを書いて/作って/まとめて", "この機能アイデアを要件ドキュメントにして", "既存のPRDをテンプレートに合わせて整形して" — even without the literal word "PRD" when the ask is a Why/What-level requirements doc for stakeholders and engineers. Interviews the user section by section instead of guessing, keeps content at Why/What only and never How (no tech stack, architecture, or implementation approach), and refines prose sections via the japanese-tech-writing skill. Do not use for single use-case descriptions or plain user-story lists (use-case-writer's job), technical design docs, architecture decision records (ADR), meeting notes, or after-the-fact documentation of an already-shipped feature.
model: opus
---

# PRD作成

## 目的

関係者に Why（なぜやるか）と What（何をやるか）を理解してもらい、後続のエンジニアに要件をパスするための PRD を作成する。
**How（どう実装するか）には踏み込まない。** 技術選定・実装方式の提案が混ざりそうになったら、それは設計ドキュメント側の責務として除外する。

## 原則

- **Why/What の純度**: How が混入した瞬間に、PRD は設計ドキュメントに変質する。エンジニアが「なぜ作るか」を自分で考える余地を奪わない。
- **空欄より TBD**: 憶測で埋めた文章は後工程を誤誘導する。わからないことはわからないと書く。
- **未確定を確定に見せない**: 材料を集める段階の文書で「結論」と書かない。「現時点の案」のように、確定でないことが読み手に分かる語を使う。他ページを参照するときも、決着していないなら「〜で扱う」と書き、「〜で結論を出した」と書かない。
- **サマリーは最後**: 全体像が固まる前に書いたサマリーは嘘をつく。

## テンプレート

セクション構成は [references/template.md](references/template.md) に固定されている。順序・見出し・表の列を変えない。

セクション順: サマリー → 背景・問題定義 → 目標・成功指標 → 関係者 → タイムラインとスコープ → システム概要 → 要件 → ユーザーシナリオ → 画面イメージ → 前提条件・依存関係・制約 → オープンイシュー → Q&A・意思決定ログ

## 進め方

1. `references/template.md` を読み込み、コピーして作業ファイルとする。
2. 対象のプロダクト・機能が何かをユーザーに確認する（曖昧なまま埋め始めない）。
3. **文章セクションの執筆を始める前に、`japanese-tech-writing` スキルをskillツールで読み込む（MUST）。** 読み込み前にサマリー・背景・ユーザーシナリオ等の文章セクションを書き始めない。読み飛ばすと執筆後の推敲が後追いの修正になり、構成レベルの手戻りが発生する。
4. セクションを順番に埋める。各セクションで情報が不足している場合は、憶測で埋めずユーザーに質問する。特に以下は省略しやすいので注意する：
   - 「目標・成功指標」の数値 KPI（定性的な言葉だけで済ませない）
   - 「タイムラインとスコープ」のスコープ外
   - 「システム概要」の mermaid 図（文章だけで済ませず、簡易でも図を描く）
5. 「サマリー」は他のセクションを埋め終えてから最後に書く（全体像が固まってから 3〜5 行に要約する方が精度が高い）。
6. 各セクションの記述が How に踏み込んでいないか確認する。実装方法・技術スタック・ライブラリ名などが出てきたら、その記述を削除するかオープンイシューへ移す。
7. 文章として書くセクション（サマリー、背景・問題定義、ユーザーシナリオなど）を、手順 3 で読み込んだ `japanese-tech-writing` スキルの規範に照らして推敲する。
8. 提示する前に、短くするための見直しを通す（MUST）。`japanese-tech-writing` の推敲の順序 7 に従い、表のセルを 1 文程度に削る。要件の表では、要件は何をするかだけ、理由は満たさないと何が起きるかを 1 文、受け入れ条件は確かめる結果だけを書き、要件の言い直しにしない。ほかの PRD や外部製品が受け持つことは、要件に書かず参照で済ませる。読み手が「冗長で読みにくい」と感じた PRD は、要件の中身が正しくても差し戻しになる。
9. 完成した PRD をユーザーに提示し、レビューを受ける。

## アウトプット

- ファイル名: `prd-{機能名}-{YYYY-MM-DD}.md`
- 保存先: ユーザーが指定した場所。未指定の場合はファイルを作らず、チャット上にインラインで提示する。

## 対象外（このスキルを使わないケース）

- 技術設計ドキュメント（How に踏み込む必要があるもの）
- アーキテクチャ決定記録（ADR）
- 会議メモ・議事録
- すでに実装済みの機能の事後ドキュメント化

## 成功基準

- 全 12 セクションが揃っている（画面イメージのみ TODO で許容）
- サマリーが 3〜5 行で、関係者が読んで概要を把握できる
- 目標・成功指標の表に数値 KPI が入っている（「TBD」の場合はオープンイシューに記載されている）
- スコープ外が具体的に列挙されている（空欄のまま提出していない）
- How（実装方法・技術選定）に関する記述が本文に残っていない
- システム概要に mermaid 図が含まれている
- 未確定の内容に「結論」「決定」の語を当てていない
- 憶測で埋めた空欄がなく、不明点は「TBD」またはオープンイシューとして明示されている
- 文章セクションが `japanese-tech-writing` スキルの規範で推敲されている
- 提示の前に短くするための見直しを通しており、表のセルが 1 文程度で、受け入れ条件が要件の言い直しになっていない
