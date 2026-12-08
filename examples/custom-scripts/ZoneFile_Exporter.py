from pathlib import Path

from jinja2 import DictLoader, Environment

from extras.scripts import BooleanVar, ObjectVar, Script, StringVar
from netbox_dns.models import View, Zone


def rm_tree(path):
    for child in path.iterdir():
        if child.is_file():
            child.unlink()
        else:
            rm_tree(child)

    path.rmdir()


name = "NetBox DNS Zone File Exporter"


class ZoneFileExporter(Script):
    class Meta:
        name = "Zone File Exporter"
        description = (
            "This custom script can be used to export zone data to the file system"
        )
        commit_default = True

    view = ObjectVar(
        model=View,
        required=False,
    )
    zone = ObjectVar(
        model=Zone,
        query_params={
            "active": True,
            "view_id": "$view",
        },
        required=False,
    )
    export_path = StringVar(
        label="Export Path",
        description="Base path for the zone file export",
        default=str(Path.home() / "netbox-dns-export"),
    )
    zone_file_name_template = StringVar(
        label="Zone File Name Template",
        description="Jinja 2 template for the zone file path below the base directory",
        default="{{ zone.view.name }}/{{ zone.name }}.db",
    )
    remove_existing_data = BooleanVar(
        description="Clean up existing data before exporting",
        default=True,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._zone_file_content_template = """\
{% set records = zone.records.filter(active=True) -%}
;
; Zone file for zone {{ zone.name }} [{{ zone.view.name }}]
;

$TTL {{ zone.default_ttl }}

{% set soarecord = records | selectattr('status', 'equalto', 'active') | selectattr('type', 'equalto', 'SOA') | first -%}
{{ soarecord.name.ljust(32) }}    {{ (soarecord.ttl|string if soarecord.ttl is not none else '').ljust(8) }} IN {{soarecord.type.ljust(8) }}    {{ soarecord.value }}

{% for record in records|selectattr('status', 'equalto', 'active') | selectattr('type', 'equalto', 'NS') | sort(attribute='name') -%}
{{ record.name.ljust(32) }}    {{ (record.ttl | string if record.ttl is not none else '').ljust(8) }} IN {{ record.type.ljust(8) }}    {{ record.value }}
{% endfor %}
{% for record in records | selectattr('status', 'equalto', 'active') | rejectattr('type', 'in', ['SOA', 'NS']) -%}
{% if record.type in ['TXT', 'HINFO'] and not record.value.startswith('"') -%}
{{ record.name.ljust(32) }}    {{ (record.ttl | string if record.ttl is not none else '').ljust(8) }} IN {{ record.type.ljust(8) }}    "{{ record.value }}"
{% else -%}
{{ record.name.ljust(32) }}    {{ (record.ttl | string if record.ttl is not none else '').ljust(8) }} IN {{ record.type.ljust(8) }}    {{ record.value }}
{% endif -%}
{% endfor %}\
"""  # noqa: E501

    def run(self, data, commit):
        view = data.get("view")
        zone = data.get("zone")
        export_path = Path(data.get("export_path"))
        remove_existing_data = data.get("remove_existing_data")

        jinja_env = Environment(
            loader=DictLoader(
                {
                    "file_content": self._zone_file_content_template,
                    "file_name": data.get("zone_file_name_template"),
                }
            ),
            autoescape=False,
        )

        file_content_template = jinja_env.get_template("file_content")
        file_name_template = jinja_env.get_template("file_name")

        if view is None and zone is None:
            zones = Zone.objects.filter(active=True)
        elif zone is None:
            zones = Zone.objects.filter(view=view, active=True)
        else:
            zones = [zone]

        if remove_existing_data and export_path.exists():
            self.log_info(f"Deleting the old export path {export_path}")
            try:
                rm_tree(export_path)
            except OSError as exc:
                self.log_failure(f"Could not remove the old export tree: {exc}")
                return

        for zone in zones:
            file_name = export_path / file_name_template.render(zone=zone)

            try:
                file_path = file_name.parent
                file_path.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                self.log_failure(f"Could not create {file_path}: {exc}")
                return

            self.log_info(f"Exporting zone {zone}")

            file_content = file_content_template.render(zone=zone)
            try:
                with open(file_name, "wb") as file:
                    file.write(file_content.encode("UTF-8"))
            except OSError as exc:
                self.log_failure(f"Could not create file {file_name}: {exc}")
                continue
