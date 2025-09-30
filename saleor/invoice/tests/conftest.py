"""Fixtures for invoice tests."""
import pytest

from ...channel import AllocationStrategy
from ...channel.models import Channel
from ...tax.tests.fixtures.utils import create_channel_tax_configuration


@pytest.fixture
def channel_INR(db):
    """Create a channel with INR currency for Indian market."""
    channel = Channel.objects.create(
        name="India Channel",
        slug="india-channel",
        currency_code="INR",
        default_country="IN",
        is_active=True,
        allocation_strategy=AllocationStrategy.PRIORITIZE_HIGH_STOCK,
    )
    create_channel_tax_configuration(channel)
    return channel
