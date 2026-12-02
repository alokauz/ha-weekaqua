from unittest.mock import patch

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def mock_bluetooth_stack():
    """Don't start Home Assistant's real Bluetooth/USB components in tests.

    They depend on the machine (BlueZ, D-Bus, USB), which differs between CI
    runner images; the tests fake the Bluetooth client themselves.
    """
    with patch("homeassistant.components.bluetooth.async_setup", return_value=True), patch(
        "homeassistant.components.bluetooth_adapters.async_setup", return_value=True, create=True
    ), patch("homeassistant.components.usb.async_setup", return_value=True):
        yield


class FakeBluetoothTracking:
    """Home Assistant's Bluetooth presence tracking, driven by the tests."""

    def __init__(self):
        self.gone = []        # async_track_unavailable callbacks
        self.advertised = []  # async_register_callback callbacks
        self.present = True   # async_address_present

    def track_unavailable(self, hass, callback, address, connectable=True):
        self.gone.append(callback)
        return lambda: self.gone.remove(callback)

    def register_callback(self, hass, callback, matcher, mode):
        self.advertised.append(callback)
        return lambda: self.advertised.remove(callback)

    def lose(self):
        for callback in list(self.gone):
            callback(None)

    def see(self):
        for callback in list(self.advertised):
            callback(None, None)


@pytest.fixture(autouse=True)
def bluetooth_tracking():
    fake = FakeBluetoothTracking()
    base = "custom_components.weekaqua.device.bluetooth."
    with patch(base + "async_track_unavailable", fake.track_unavailable), patch(
        base + "async_register_callback", fake.register_callback
    ), patch(base + "async_address_present", lambda *a, **k: fake.present):
        yield fake
