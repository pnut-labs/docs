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
| Initials, a number's kind, the name a contact shows | `phone_words.c` |
| The views, the events, a call asked | `phoneapp.c` ([Phone](phone.md)) |

It opens from Menu's Contacts tile and Home's right softkey (the view
`contacts` in Welcome), or from the header's view menu in the app.

## The list

One list, **favourites first**, in the order Contacts gives it, read whole
when shown: up to 1000 contacts, as many as Contacts keeps. Each row: the
contact's initials (two letters, by character), or a phone when its name
is a number; its name; its default number.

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
and last names, else its default number or first address. Its items, in
turn:

- its **numbers**, the default first, each labelled by its kind (Mobile,
  Home, Work, Other);
- its email addresses, its LoRa nodes;
- its full name, and its Show as when it has one.

| Key | Does |
|---|---|
| E, Enter or the middle softkey (Call) | calls the number focused (only the numbers take the focus; the softkey is off for a contact with none) |
| C, or Options › Call | calls the number focused, else the default one |
| T, or Options › Edit contact | Edit |
| F, or Options › Add to favourites / Remove from favourites | flips Favourite |
| X, or Options › Delete contact | asks first, as on the list |
| Back | the screen it came from: the list, or Recent |

A number that is an emergency number is asked about first: see
[Phone](phone.md#emergency-numbers).

## Edit and New contact

A **Form** of two pages:

1. First name, Last name, Show as;
2. up to **4 numbers**, each labelled by its kind ("· default" on the one
   called when there are others), Add number; up to **2 email
   addresses**, Add email; Favourite, a switch.

A new number's kind is the first of Mobile, Home and Work the contact has
not got, else Other.

| Key | Does |
|---|---|
| On a number: K, or Options › Change kind | a Choice of Mobile, Home, Work, Other |
| On a number: M, or Options › Make default | the number called |
| On a number or an address: X, or Options › Remove | removes it |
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
    addresses than its rows, LoRa nodes, an address past 64 bytes — is
    put back as it was.

!!! info "Why a save is tried twice"
    A contact changed elsewhere since Edit read it (the shell, say) is
    refused with `CHANGED`. Edit reads its new revision and saves over
    it, once; refused again, it says "Couldn't save".

## Its place, and changes

The contact open, and Edit's place (its contact's screen, or for a new
one not saved the screen it came from), are in the resume token with the
view. The contacts topic tells when contacts changed: the list or the
contact on top is read again; Edit is never read again under the owner's
typing. Names, numbers and addresses are never logged.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_phoneapp.c` | the list, a contact, Favourite, Delete asked first, Edit and New (pages, kinds, default, remove, discard, nothing typed, a save refused and retried, saved when stopped), against a fake Contacts |
| `tests/unit/test_ui_phone.c` | the screens as the system UI draws them: `tests/screens/phone-contact*.png`, `phone-edit*.png`, `phone-new.png`, `phone-kind.png`, `phone-delete.png`, `phone-discard.png` |
