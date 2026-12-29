# Contacts

The Contacts tile opens the Phone app, `org.pnut.phone`, on its contacts'
list: one app behind two tiles
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md),
[RFC 0038](https://github.com/pnut-labs/design/blob/master/rfcs/0038-contacts.md)).
This page has the list, a contact and Edit; Dial, Recent and the app's
start are on [Phone](phone.md). The contacts themselves are kept by the
Contacts service, in the data program: see
[Contacts](../subsystems/contacts.md) and its interface,
[Contacts](../interfaces/contacts.md).

| Part | Code |
|---|---|
| The list, a contact's screen, Favourite, Delete | [`src/apps/phone/phone_contacts.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/phone_contacts.c) |
| Edit and New contact | [`phone_edit.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/phone_edit.c) |
| A LoRa node's key or link, and a contact's whole keys | [`phone_node.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/phone_node.c) |
| Initials, a number's kind, the name a contact shows | `phone_words.c` |
| The views, the events, a call asked | `phoneapp.c` ([Phone](phone.md)) |

It opens from Menu's Contacts tile and Home's right softkey (the view
`contacts` in Welcome), or from the header's view menu in the app.

## The list

One list, **favourites first**, in the order Contacts gives it, read whole
when shown: up to 1000 contacts, as many as Contacts keeps. Each row: the
contact's initials (two letters, by character), or a phone when its name
is a number; its name; its default number. A contact with a LoRa node and no
number says "LoRa node" in the number's place.

| Key | Does |
|---|---|
| E, Enter, a tap | open the contact |
| N, or Options › New contact | Edit, for a new one |
| C, or Options › Call | call the contact's default number |
| T, or Options › Edit contact | Edit |
| X, or Options › Delete contact | asks "Delete …?" ("Numbers and addresses go from this phone. Calls stay in Recent."), then deletes it |

With none: "No contacts", "New adds one. Recent offers Add to contacts for
numbers you called.", and New on the middle softkey. When they could not
be read: "Couldn't read contacts", "They are read again when you come
back."

## A contact

A **Detail**, titled with the name it shows: its Show as, else its first
and last names, else its default number, its first address or its first node's
id, written short. Its items, in turn:

- its **numbers**, the default first, each labelled by its kind (Mobile,
  Home, Work, Other);
- its email addresses;
- its **LoRa nodes**, each labelled by its mesh ("MeshCore node"; "LoRa node"
  for a mesh libpnut does not know), its id written short;
- its full name, and its Show as when it has one.

| Key | Does |
|---|---|
| E, Enter or the middle softkey (Call) | calls the number focused (only the numbers take the focus; the softkey is off for a contact with none) |
| C, or Options › Call | calls the number focused, else the default one |
| T, or Options › Edit contact | Edit |
| K, or Options › Show whole key (with a node) | the ids of its nodes, whole, to compare with another phone's |
| F, or Options › Add to favourites / Remove from favourites | flips Favourite |
| X, or Options › Delete contact | asks first, as on the list |
| Back | the screen it came from: the list, or Recent |

A number that is an emergency number is asked about first: see
[Phone](phone.md#emergency-numbers).

A contact with a node and no number has nothing to call. Its middle softkey is
to be Message, and is off until the app can ask Messages for a conversation
with a node ([pnut-os#140](https://github.com/pnut-labs/pnut-os/issues/140)).

## Edit and New contact

A **Form**, its rows in turn:

- First name, Last name, Show as;
- its **LoRa nodes**, up to 4;
- up to **4 numbers**, each labelled by its kind ("· default" on the one
  called when there are others), and Add number;
- Add node, while there are fewer than 4;
- up to **2 email addresses**, and Add email;
- Favourite, a switch.

A new number's kind is the first of Mobile, Home and Work the contact has
not got, else Other.

| Key | Does |
|---|---|
| On a number: K, or Options › Change kind | a Choice of Mobile, Home, Work, Other |
| On a number: M, or Options › Make default | the number called |
| On a node, or Add node | opens [its page](#a-lora-node) |
| On a number, an address or a node: X, or Options › Remove | removes it |
| Options › Discard changes | asks "Discard your changes?", then leaves unsaved |
| Back | **saves**, if anything changed, then the contact's screen |

Back is Done: there is no Save. **New** with nothing typed saves nothing,
also when Add to contacts filled in the number. A save that fails shows
the Form again as typed, titled "Couldn't save". Stopped behind (another
app opened), Edit's changes are saved as Back would save them, and the
app leaves once they are.

!!! info "Why Edit keeps what it does not show"
    Contacts takes a contact whole (Put). Edit changes in place the
    contact Get gave, so what it does not show — more numbers or
    addresses than its rows, an address past 64 bytes — is put back as it
    was.

!!! info "Why a save is tried twice"
    A contact changed elsewhere since Edit read it (the shell, say) is
    refused with `CHANGED`. Edit reads its new revision and saves over
    it, once; refused again, it says "Couldn't save".

### A LoRa node

A node's page is an [Editor](../system-ui/templates.md#editor), for its key or
a link to it. A node added here is MeshCore's, the one mesh whose ids have a
form so far.

![New contact, with a MeshCore node "C3D4 0123 … 89AB" under the names, and Add node under Add number](contact-new-node.png){ .screen width="240" }
![Add by key or link: a key not yet whole, and under it "52 of 64 digits · or a meshcore:// link"](contact-node-typing.png){ .screen width="240" }
![The same page with a whole key: "Whole key · they need yours too", and Next](contact-node-whole.png){ .screen width="240" }

- **The key** is 64 hexadecimal digits, in capitals or small letters, with
  spaces and new lines anywhere. **A link** is what MeshCore's own app shares,
  `meshcore://contact/add?...`: only the key is taken from it, never the name.
- **The line** under it counts the digits as they come, or says what is wrong:
  a character no key has, too many digits, a link cut short.
- **Next** comes with the last digit. It puts the node into Edit; nothing is
  saved before Edit is left. A node the contact has already is not put twice.
- **Cancel** leaves the contact as it was.

"They need yours too": a MeshCore node drops, without a word, what comes from a
key it does not know. So the other owner has to add this phone's node as well.

**Show whole key** gives each of the contact's ids under its mesh, in lines of
16 digits. A short id proves nothing: anybody can make a key that starts and
ends the same.

![Whole key: MeshCore node, and its 64 digits in four lines](contact-key.png){ .screen width="240" }

## Its place, and changes

The contact open, and Edit's place (its contact's screen, or for a new
one not saved the screen it came from), are in the resume token with the
view. The contacts topic tells when contacts changed: the list or the
contact on top is read again; Edit is never read again under the owner's
typing. A node's page counts as Edit: a key typed and not yet taken with Next is
not kept when the app is stopped. Names, numbers, addresses and nodes' ids are
never logged.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_phoneapp.c` | the list, a contact, Favourite, Delete asked first, Edit and New (pages, kinds, default, remove, discard, nothing typed, a save refused and retried, saved when stopped), a node added, wrong, changed and one too many (`test_phoneapp_node*`), against a fake Contacts |
| `tests/unit/test_ui_phone.c` | the screens as the system UI draws them: `tests/screens/phone-contact*.png`, `phone-edit*.png`, `phone-new*.png`, `phone-node*.png`, `phone-key.png`, `phone-kind.png`, `phone-delete.png`, `phone-discard.png` |
