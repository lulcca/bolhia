import pytest
from langfuse.types import MaskOtelSpansParams, OtelSpanData, OtelSpanIdentifier

from app.tracing import mask_contacts, mask_contacts_in_spans


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("my email is ana@example.com", "my email is [email]"),
        ("call +1 (555) 201-3344 please", "call [phone] please"),
        ("or 555-867-5309", "or [phone]"),
        # Not contacts: kept as they are.
        ("200 croissants for 15 people", "200 croissants for 15 people"),
        ("open 7:00-19:00, cakes from 12.50 - 15.00", "open 7:00-19:00, cakes from 12.50 - 15.00"),
    ],
)
def test_mask_contacts(text: str, masked: str) -> None:
    assert mask_contacts(text) == masked


def span(attributes: dict) -> OtelSpanData:
    return OtelSpanData(
        trace_id="a" * 32,
        span_id="b" * 16,
        parent_span_id=None,
        name="chat gpt-6-luna",
        instrumentation_scope_name="pydantic-ai",
        instrumentation_scope_version=None,
        attributes=attributes,
        resource_attributes={},
    )


def test_contacts_are_masked_in_every_text_attribute_but_ids() -> None:
    identifier = OtelSpanIdentifier(trace_id="a" * 32, span_id="b" * 16)
    attributes = {
        "gen_ai.input.messages": '[{"role":"user","parts":[{"type":"text","content":"I am joe@mail.com"}]}]',
        "gen_ai.tool.call.arguments": '{"contact":"+55 11 91234-5678"}',
        "gen_ai.conversation.id": "1234567-8901",  # looks like a phone, but it's an ID
        "gen_ai.usage.input_tokens": 475,  # numbers aren't text: untouched
        "gen_ai.request.model": "gpt-6-luna",  # nothing to mask: no patch
    }

    result = mask_contacts_in_spans(params=MaskOtelSpansParams(spans={identifier: span(attributes)}))

    assert result.span_patches[identifier].set_attributes == {
        "gen_ai.input.messages": '[{"role":"user","parts":[{"type":"text","content":"I am [email]"}]}]',
        "gen_ai.tool.call.arguments": '{"contact":"[phone]"}',
    }


def test_spans_without_contacts_are_left_alone() -> None:
    identifier = OtelSpanIdentifier(trace_id="a" * 32, span_id="b" * 16)
    params = MaskOtelSpansParams(spans={identifier: span({"final_result": "We open at 7 am."})})
    assert mask_contacts_in_spans(params=params).span_patches == {}
