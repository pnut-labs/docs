# How to help

pnut-os is an operating system for small phones, built on Apache NuttX,
for the LilyGo T-Deck Max. It is young, it runs on one device, and every
part is written from a design that is public. Help of every size is
welcome: a report of what broke, a translation, a page, an app.

The rules are in pnut-os's
[CONTRIBUTING.md](https://github.com/pnut-labs/pnut-os/blob/master/CONTRIBUTING.md);
this page says where to start.

## Where it stands

What `master` has today:

- **The services**, in a few programs: the modem (SIM, calls, SMS, mobile
  data), Wi-Fi, LoRa with the MeshCore mesh on it (its screens are not built
  yet), GNSS, the motion sensors, the vibration motor, the speaker, settings,
  the clock and alarms, notifications, firmware updates
  ([Subsystems](../subsystems/startup.md), and the
  [Interfaces](../interfaces/index.md)).
- **The system UI** on the e-paper screen: Home, Menu, Settings, the
  notifications, and the apps' screens in its templates
  ([System UI](../system-ui/screens.md)).
- **Twelve native apps**: Messages, Phone with Contacts, Calendar,
  Reminders, Notes, Clock, Files, Calculator, Radio, Weather, Twofold, Chess
  ([Writing an app](../apps/index.md)).
- **Languages:** English built in, Polish and French as packs.

Planned: apps as WebAssembly packages, by RFCs 0008 (the runtime), 0009
(packages) and 0021 (the SDK), accepted and not built yet. The
[RFCs](https://github.com/pnut-labs/design/tree/master/rfcs) are the
plan; pnut-os's [issues](https://github.com/pnut-labs/pnut-os/issues) are
the work.

## Ways to help

| You can | Start with |
|---|---|
| **Try it on a T-Deck Max** and report what breaks | [Building](../getting-started/building.md), [Flashing](../getting-started/flashing.md), then an [issue](https://github.com/pnut-labs/pnut-os/issues/new/choose) with the bug template. Read the [traps](../traps.md) first. Logs and pictures of the screen can show other people's numbers, names and networks: replace them before you post |
| **Fix a bug** | an [issue](https://github.com/pnut-labs/pnut-os/issues); a fix comes with a test that fails without it ([Testing](../testing/index.md)) |
| **Improve these docs** | [Writing these docs](../writing.md); the source is [pnut-labs/docs](https://github.com/pnut-labs/docs). An Interfaces page is changed by its `.proto` comment in pnut-os |
| **Translate** | [Languages](../system-ui/languages.md): a string in every catalogue, or a new language |
| **Add a font** | [Fonts](../system-ui/fonts.md): preparing a font and adding it as a font pack. A new font starts as an issue, and its licence is checked first ([AGENTS.md](https://github.com/pnut-labs/pnut-os/blob/master/AGENTS.md#fonts)) |
| **Write an app** | [Your first app](../apps/tutorial/index.md), then [Writing an app](../apps/index.md). An app for the tree starts as an issue |
| **Work on a service** | its page under Subsystems and its RFC; a new service or interface starts as an RFC |
| **Shape the design** | the RFCs in [pnut-labs/design](https://github.com/pnut-labs/design): read them, comment on a pull request there, or propose one from its template |

No phone? The unit tests, the screens' tests and the simulator run on a
computer: the system UI's tests draw every screen as a picture
([Testing](../testing/index.md#screens)). The simulator has no screen.

## Where work is tracked

| Where | What |
|---|---|
| [pnut-labs/pnut-os](https://github.com/pnut-labs/pnut-os) | the system and its tests; its [issues](https://github.com/pnut-labs/pnut-os/issues) are the open work, the NuttX forks' too |
| [pnut-labs/design](https://github.com/pnut-labs/design) | the RFCs, and Discussions for ideas before they are proposals |
| [pnut-labs/docs](https://github.com/pnut-labs/docs) | this site |
| [pnut-labs/nuttx](https://github.com/pnut-labs/nuttx), [pnut-labs/nuttx-apps](https://github.com/pnut-labs/nuttx-apps) | the forks of NuttX and its apps: the board, its drivers, kernel changes |

## How a change gets in

In short; [CONTRIBUTING.md](https://github.com/pnut-labs/pnut-os/blob/master/CONTRIBUTING.md)
has the rules:

- A small fix is a pull request. Anything larger starts as an issue,
  which is enough for a change within an accepted RFC. A new service,
  interface or setting the owner sees needs an RFC or an amendment
  first.
- Made-up data only, everywhere: code, tests, logs, pictures, commit
  messages, issues and pull requests.
- The change comes with its tests, passes `make style` and `make test`,
  keeps its screens with `make screens`, and translates its strings.
- A change of behaviour comes with its page here, in a pull request to
  the docs that merges after the pnut-os one.
- CI must pass. A pull request is squash-merged: its title and
  description become the commit.

pnut-os is under Apache-2.0; what you contribute is too. A file from
elsewhere comes under a licence compatible with Apache-2.0, for example
MIT, BSD, ISC, Apache-2.0, zlib, the SIL Open Font License for fonts, or
public domain; GPL or LGPL only with the maintainer's yes
(CONTRIBUTING.md). Report a security problem privately, as
[SECURITY.md](https://github.com/pnut-labs/pnut-os/blob/master/SECURITY.md)
says, never in an issue.

## With an AI coding agent

AI-assisted work is welcome, on the terms CONTRIBUTING.md gives: the
person who opens the pull request has read every line and answers for
it, and each of their commits made with a tool ends with an
`Assisted-by: <tool>:<model>` trailer (the maintainers' own commits name
the tool with `Co-Authored-By:`). Translations an agent wrote are
welcome too: the pull request says they are machine-written, so that a
native speaker can check them.

- Point the agent at `AGENTS.md`: pnut-os's
  ([AGENTS.md](https://github.com/pnut-labs/pnut-os/blob/master/AGENTS.md))
  has what to read, the repository's map, the commands, the conventions
  and the hard rules; the docs repository has its own.
- This site is listed for language models in
  [llms.txt](../llms.txt): every page of the menu, with a line on what
  it holds.
- The rules hold for what the agent writes as for what you write:
  made-up data, tests that are seen to fail, nothing sent or dialled from
  a real phone.

## Where to ask

- About the code: an [issue](https://github.com/pnut-labs/pnut-os/issues)
  in pnut-os.
- About the design, or an idea before it is a proposal: the design
  repository's [Discussions](https://github.com/pnut-labs/design/discussions).
