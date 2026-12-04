"""Pydantic models for local topology inventory (D2 diagrams). No external URLs allowed."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator

_URL_RE = re.compile(r"https?://", re.IGNORECASE)


def _reject_urls(value: str, field_name: str) -> str:
    if _URL_RE.search(value):
        raise ValueError(f"{field_name} must not contain http(s) URLs")
    return value


class InventoryMeta(BaseModel):
    name: str
    version: int = 1
    description: str | None = None

    @field_validator("name", "description", mode="before")
    @classmethod
    def no_urls_meta(cls, v: Any, info: ValidationInfo) -> Any:
        if v is None or not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


class Site(BaseModel):
    id: str
    name: str
    code: str

    @field_validator("id", "name", "code", mode="before")
    @classmethod
    def no_urls_site(cls, v: Any, info: ValidationInfo) -> Any:
        if not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


class DeviceGroup(BaseModel):
    id: str
    name: str
    site_id: str

    @field_validator("id", "name", "site_id", mode="before")
    @classmethod
    def no_urls_group(cls, v: Any, info: ValidationInfo) -> Any:
        if not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


class Vlan(BaseModel):
    id: int = Field(..., ge=0, le=4094)
    name: str
    description: str | None = None

    @field_validator("name", "description", mode="before")
    @classmethod
    def no_urls_vlan(cls, v: Any, info: ValidationInfo) -> Any:
        if v is None or not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


class Interface(BaseModel):
    name: str
    port: str
    description: str | None = None
    mode: Literal["access", "trunk", "routed"] = "routed"
    vlan_ids: list[int] = Field(default_factory=list)

    @field_validator("name", "port", "description", mode="before")
    @classmethod
    def no_urls_iface(cls, v: Any, info: ValidationInfo) -> Any:
        if v is None or not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


class Device(BaseModel):
    id: str
    name: str
    site_id: str
    group_id: str
    role: str
    status: Literal["active", "maintenance", "failed", "planned"] = "active"
    mgmt_ip: str | None = None
    platform: str | None = None
    asn: int | None = None
    interfaces: list[Interface] = Field(default_factory=list)
    zones: list[str] | None = None  # firewall security zones e.g. ["Trust","DMZ","Untrust"]

    @field_validator("id", "name", "site_id", "group_id", "role", "mgmt_ip", "platform", mode="before")
    @classmethod
    def no_urls_device(cls, v: Any, info: ValidationInfo) -> Any:
        if v is None or not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


LinkLayer = Literal["physical", "logical", "wan", "vpn", "l3vpn", "cdp_lldp", "routing_protocol"]

RoutingProtocol = Literal["bgp", "ospf", "isis", "eigrp", "static"]


class Link(BaseModel):
    id: str
    layer: LinkLayer
    link_type: str
    from_device: str
    from_port: str
    to_device: str
    to_port: str
    vlan_id: int | None = Field(default=None, ge=0, le=4094)
    protocol: RoutingProtocol | None = None  # routing protocol for routing_protocol layer
    notes: str | None = None

    @field_validator("id", "link_type", "from_device", "from_port", "to_device", "to_port", "notes", mode="before")
    @classmethod
    def no_urls_link(cls, v: Any, info: ValidationInfo) -> Any:
        if v is None or not isinstance(v, str):
            return v
        return _reject_urls(v, str(info.field_name))


class TopologyInventory(BaseModel):
    meta: InventoryMeta
    sites: list[Site]
    device_groups: list[DeviceGroup]
    vlans: list[Vlan]
    devices: list[Device]
    links: list[Link]

    @model_validator(mode="after")
    def cross_refs(self) -> TopologyInventory:
        site_ids = {s.id for s in self.sites}
        group_ids = {g.id for g in self.device_groups}
        device_names = {d.name for d in self.devices}
        for d in self.devices:
            if d.site_id not in site_ids:
                raise ValueError(f"device {d.id} references unknown site_id {d.site_id}")
            if d.group_id not in group_ids:
                raise ValueError(f"device {d.id} references unknown group_id {d.group_id}")
        for g in self.device_groups:
            if g.site_id not in site_ids:
                raise ValueError(f"group {g.id} references unknown site_id {g.site_id}")
        for link in self.links:
            if link.from_device not in device_names:
                raise ValueError(f"link {link.id} unknown from_device {link.from_device}")
            if link.to_device not in device_names:
                raise ValueError(f"link {link.id} unknown to_device {link.to_device}")
        return self
