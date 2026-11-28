# Learning Engineering Studio

**v2.5.0 · Agent Skill for educational engineering**

Система совместного проектирования научных курсов, виртуальных лабораторий, учебных текстов и мультимедиа. Объединяет развивающее обучение, теорию деятельности, 4C/ID, ICAP, продуктивную неудачу, мотивацию, метапознание, научный сторителлинг и редакторский аудит AI-slop.

## Установка

Используется [Vercel Skills CLI](https://github.com/vercel-labs/skills). Для актуального Vercel CLI требуется Node.js >=22.20.0, npm и сеть.

```bash
npx skills add myahlovvlad/Learning-engineering-studio
```

Глобальная установка для Codex, Claude Code и Qwen Code:

```bash
npx skills add myahlovvlad/Learning-engineering-studio --skill learning-engineering-studio -g -a codex claude-code qwen-code
```

Без -g установка выполняется в проект. Для других агентов выбирайте поддерживаемую среду в интерактивном меню. Подробности и альтернативы для ChatGPT, Perplexity, DeepSeek: [Installation](references/installation.md). Нативный импорт облачных Skills зависит от платформы; npx не устанавливает их в облачный аккаунт.

## MCP — реальные инструменты агента

Нативный локальный stdio-сервер, Python >=3.10, без API-ключа и внешних зависимостей. 23 основных инструмента; ещё 2 при явном включении отдельной ученической базы.

```bash
git clone https://github.com/myahlovvlad/Learning-engineering-studio.git
cd Learning-engineering-studio
python scripts/les_mcp.py --help
python scripts/install_skill.py
python scripts/install_skill.py --smoke --source .
```

Команда проверки preflight не меняет конфигурацию. Smoke выполняет реальную установку Vercel в изолированном временном проекте при наличии сети. Для регистрации MCP используйте абсолютные пути (пример PowerShell в [MCP guide](references/mcp.md)). Отдельный npm-launcher без публикации в реестре:

```bash
npx --yes --package=github:myahlovvlad/Learning-engineering-studio les-mcp --db /absolute/path/project.sqlite
```

GitHub-вариант команды требует сети и пока не испытан в целевых клиентах. Локальный npm tarball → npx → MCP → SQLite проверен.

## Быстрый старт

Обратитесь к агенту: «Используй learning-engineering-studio. Спроектируй вводный модуль по ВЭЖХ для студентов первого курса. Проведи Grill Me, покажи минидемонстрации вариантов и подготовь учебный фрагмент».

| Режим | Результат |
|---|---|
| COURSE | Полный курс, задания, оценивание, пакет LMS |
| LAB | Модель прибора, сценарии экспериментов, требования к симулятору |
| HYBRID | Курс с виртуальным практикумом |
| MEDIA | Учебный текст, сценарий, раскадровка и мультимедиа |

## Как устроено взаимодействие

DISCOVER → ALIGN → PROTOTYPE → REVIEW → REFINE / BUILD → VERIFY → RELEASE.

До пяти уточняющих вопросов за раунд. Для каждого существенного выбора — назначение, сопоставимый минипример результата, компромиссы и рекомендация. После выбора — прототип или реализация, обратная связь и проверка. Ясные запросы выполняются без искусственных остановок.

| Команда | Назначение | Когда применять | Результат |
|---|---|---|---|
| /grill | Уточнить требования | Не определена задача | До пяти вопросов с примерами |
| /prototype | Проверить направление | До масштабирования | Репрезентативный фрагмент |
| /humanize | Улучшить естественность | Содержание устраивает | Литературная редакция |
| /logic | Восстановить связность | Есть смысловые разрывы | Перестроенное объяснение |
| /interact | Добавить активное чтение | Нужна деятельность ученика | Задания и обратная связь |
| /audit | Проверить качество | Перед выпуском | Реестр замечаний |
| /build | Реализовать объём | Решения согласованы | Полный артефакт |

Рекомендуемый следующий шаг при неопределённой задаче — /grill; при согласованных требованиях — /build. Команды являются диалоговыми соглашениями, а не встроенными slash-командами всех платформ.

## Архитектура

- [SKILL.md](SKILL.md) — канонический оркестратор.
- [Педагогический фундамент](references/foundations.md), [мотивация и рефлексия](references/motivation-metacognition.md).
- [Курсы](references/course.md), [лаборатории](references/lab.md).
- [Инженерия текста](references/text-engineering.md), [нарратив](references/narrative-patterns.md), [Anti-Slop](references/anti-slop.md).
- [Диалог](references/dialogue-protocol.md), [демонстрации](references/demonstration-protocol.md), [быстрые команды](references/quick-commands.md).
- [JSON Schema сессии](schemas/interaction-session.schema.json), [пример](examples/interaction-session.json).
- [Локальный Runtime](scripts/les_runtime.py), [модель попыток ученика](scripts/learner_state.py), [документация](references/runtime.md).

## Локальный Runtime

Python 3.10+, стандартная библиотека и SQLite. Запускайте из каталога репозитория или установленного скилла:

```bash
python scripts/les_runtime.py --db project.sqlite init demo
python scripts/les_runtime.py --db project.sqlite advance demo ALIGN --base 0
python scripts/les_runtime.py --db project.sqlite show demo
python scripts/learner_state.py --db learner.sqlite record L1 T1 60 --prediction 80
python -m unittest discover -s tests -v
```

Храните данные проекта и учащихся отдельно; не публикуйте реальные записи учащихся. Runtime контролирует версии, переходы, блокировки и транзитивные зависимости; ИИ предлагает содержание, но не подменяет программные проверки.

## Статус и ограничения

Это релиз инструкций и локального MVP, не завершённая образовательная платформа. MCP stdio MVP реализован; полная совместимость с прежним LDM, GUI, автоматическая генерация через API, удалённый HTTP MCP и педагогическая валидация остаются за пределами релиза. Локально и в первой CI-матрице Windows/Linux пройдены 30 тестов, включая протокольные тесты и отдельный npm smoke. В локальной среде внешний Vercel CLI заблокирован (Node 22.16.0 и сеть). GitHub Actions подтвердил установку из локального checkout в каталоги Codex, Claude Code и Qwen Code на Linux; Windows и прямой GitHub-источник проверяются отдельными шагами CI. Реальная активация в Codex/Claude/Qwen ещё не проверена. См. [отчёт](docs/verification-2.4.0.md). Не трактуйте метакогнитивные показатели как психологический диагноз.

## Разработка

Изменения методологии должны сохранять научные инварианты, авторские решения, трассируемость и проверяемые критерии. См. [контроль качества](references/quality.md). Историческая версия мультимедийного скилла сохранена в references/legacy-v1.4.txt.

## Педагогический аудит (интегрированный профиль)

[Протокол пяти фаз](references/developmental-pedagogy-auditor.md) и [рубрика 19 индикаторов](references/developmental-rubric.md). Запуск: «Используй learning-engineering-studio, /dev-audit для приложенного урока». Агент предложит предметные изменения с примерами и остановится до явного согласования. /dev-ood проектирует ориентировку, /dev-approve P01 принимает конкретную правку, /dev-revalidate повторяет проверку. Профиль входит в существующую установку; доступны 8 MCP-инструментов и программный расчет. Рубрика экспертная, педагогически не валидирована.

## Developmental Pedagogy Engine 2.5.0
[Контракт и ограничения](references/developmental-engine.md). SQLite, 19 индикаторов, SHA-256 исходника, оптимистическое версионирование, точные согласованные замены, JSON Schema отчета. CI текущего релиза проверяйте отдельно; прежние результаты тестов относятся к 2.4.0.
