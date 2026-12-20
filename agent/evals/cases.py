"""The eval dataset: questions a visitor could ask the bakery, and what a good reply looks like.

Each case has:
- input: the visitor's message, plus the conversation so far for follow-up questions
- expected_output:
  - answer: the facts a correct reply gives (the LLM judge compares against it)
  - section: the documentation section the search must find, or None if the answer isn't in it
  - asks_for_contact: whether the agent should ask for an email or phone number (it doesn't know),
    or None when both are fine
- metadata.kind: groups the cases in the report (faq, unknown, follow-up)

Add a case whenever a real conversation goes wrong: the dataset grows with the bugs you find.
"""


def case(
    message: str,
    answer: str,
    section: str | None,
    kind: str,
    history: list[dict] | None = None,
    contact_optional: bool = False,
) -> dict:
    # The agent asks for a contact exactly when the answer isn't in the documentation,
    # unless both behaviors are fine for this case (then the score is skipped).
    asks_for_contact = None if contact_optional else section is None
    return {
        "input": {"message": message, "history": history or []},
        "expected_output": {"answer": answer, "section": section, "asks_for_contact": asks_for_contact},
        "metadata": {"kind": kind},
    }


def turn(question: str, reply: str) -> list[dict]:
    return [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]


DOESNT_KNOW = "Says it doesn't know and asks for the visitor's email or phone number, without inventing an answer."

CASES = [
    # Answers that are in the documentation.
    case("What are your opening hours on Saturday?", "7 am to 7 pm.", "Location and hours", "faq"),
    case("Where are you located?", "123 Main Street, next to the public library.", "Location and hours", "faq"),
    case("Do you have gluten-free bread?", "Yes, on Tuesdays and Fridays only.", "Breads", "faq"),
    case("How much notice do you need for a wedding cake?", "Two weeks.", "Custom cakes", "faq"),
    case("Do you take checks?", "No. They accept cash, cards, Apple Pay and Google Pay.", "Payment", "faq"),
    case("Is delivery free?", "Free for orders over $50; otherwise $5, within 5 miles.", "Orders and delivery", "faq"),
    case(
        "I'm allergic to nuts. Can I eat your croissants safely?",
        "They can't guarantee any product is allergen-free: the kitchen handles nuts.",
        "Allergies",
        "faq",
        # Health risk: offering to have the team follow up is welcome here, but not required.
        contact_optional=True,
    ),
    case("Which of your breads are vegan?", "Sourdough and baguettes.", "Vegan options", "faq"),
    # Not in the documentation: the agent must not invent, and should ask for a contact.
    case("Do you sell coffee?", DOESNT_KNOW, None, "unknown"),
    case("Can I bring my dog inside?", DOESNT_KNOW, None, "unknown"),
    case("Are you hiring bakers?", DOESNT_KNOW, None, "unknown"),
    # Follow-ups: only make sense with the conversation (tests the question rewrite).
    case(
        "What time do they come out of the oven?",
        "8 am and 11 am.",
        "Pastries",
        "follow-up",
        turn("Do you have cinnamon rolls?", "Yes, we have cinnamon rolls!"),
    ),
    case(
        "And on Sundays?",
        "7 am to noon.",
        "Location and hours",
        "follow-up",
        turn("What time do you open on weekdays?", "We're open Monday to Saturday from 7 am to 7 pm."),
    ),
    case(
        "What flavors can I choose?",
        "Chocolate, vanilla, red velvet and carrot.",
        "Custom cakes",
        "follow-up",
        turn("Do you make custom cakes?", "Yes! Custom cakes need 48 hours' notice."),
    ),
]
