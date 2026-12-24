"""
Streamlit app to browse the registry and mappings
"""

import json
import shlex
from pathlib import Path

import streamlit as st
from pyproject_external import Mapping, Registry
from pyproject_external._mappings import MappedSpec, PackageManager

HERE = Path(__file__).parent
#: Schema version of the data browsed by the app
SCHEMA_VERSION = "v2"
DATA = HERE / "data" / SCHEMA_VERSION
SCHEMAS = HERE / "schemas" / SCHEMA_VERSION
REGISTRY = Registry.from_default()

st.set_page_config(
    page_title="PEP 725/804 registry and mappings browser",
    page_icon="📦",
    initial_sidebar_state="expanded",
    menu_items={
        "about": """
        **📦 PEP 725/804 metadata-browser **

        Explore the central registry of package identifiers and their mapped names
        in several ecosystems.
        """
    },
)


def ecosystems():
    return sorted([f.name.rsplit(".", 2)[0] for f in DATA.glob("*.mapping.json")])


def mapping_for(ecosystem):
    return Mapping.from_path(DATA / f"{ecosystem}.mapping.json")


def goto(**params):
    st.session_state.initialized = False
    st.query_params.clear()
    st.query_params.update(params)


def parse_url():
    params = st.query_params.to_dict()
    id_ = params.pop("id", None)
    ecosystem = params.pop("ecosystem", None)
    if params:
        st.warning(f"URL contains unknown elements: {params}")
        st.stop()
    return {"id": id_, "ecosystem": ecosystem}


def render_description(definition: str):
    if description := definition.get("description"):
        st.write("\n".join([f"> {line}" for line in description.splitlines()]))
    else:
        st.write("> _No description_")


def render_urls(definition):
    if urls := definition.get("urls"):
        st.write("**🔗 Links:**")
        if hasattr(urls, "items"):
            for name, url in urls.items():
                st.write(f"- [{name}]({url})")
        else:
            if isinstance(urls, str):
                urls = [urls]
            for url in urls:
                st.write(f"- [{url}]({url})")


url_params = parse_url()
if not getattr(st.session_state, "initialized", False):
    initialized = False
    for param, value in url_params.items():
        if value:
            setattr(st.session_state, param, value)
            initialized = True
    if initialized:
        st.session_state.initialized = initialized


with st.sidebar:
    st.write("# External mappings browser")
    available_purls = list(REGISTRY)
    purl = st.selectbox(
        f"Identifier ({len(available_purls)} available)",
        options=available_purls,
        index=None,
        key="id",
        placeholder="Choose a package",
    )
    eco_options = (
        [
            eco
            for eco in ecosystems()
            if list(mapping_for(eco).iter_by_id(purl, only_mapped=True))
        ]
        if purl
        else ecosystems()
    )
    ecosystem = st.selectbox(
        "Ecosystem",
        options=eco_options,
        format_func=lambda value: mapping_for(value).name,
        index=None,
        key="ecosystem",
        placeholder=f"{len(eco_options)} mappings available"
        if purl
        else "Or browse a mapping",
    )
    st.info(
        "Did you notice any issues? Please let us know at [external-metadata-mappings]"
        "(https://github.com/jaimergp/external-metadata-mappings/issues).",
        icon="ℹ️",
    )

# Mappings detail page
if purl and ecosystem:
    st.query_params.clear()
    st.query_params.id = purl
    st.query_params.ecosystem = ecosystem
    full_mapping = mapping_for(ecosystem)
    st.write(f"# {full_mapping.name}")
    render_description(full_mapping)
    st.write(f"## `{purl}`")
    found_mapping_entries = list(full_mapping.iter_by_id(purl, only_mapped=True))
    st.write(f"{len(found_mapping_entries)} mapping(s) found:")
    for i, m in enumerate(found_mapping_entries, 1):
        st.write(f"### {i}")
        render_description(m)
        render_urls(m)
        if m["specs"]["run"]:
            specs = [MappedSpec(spec, "") for spec in m["specs"]["run"]]
            managers = full_mapping.get("package_managers", ())
            for text, command_type in (
                ("📦 Install", "install"),
                ("🔎 Query", "query"),
            ):
                if len(managers) > 1:
                    st.write(f"**{text} with:**")
                    for manager, tab in zip(
                        managers, st.tabs([m["name"] for m in managers])
                    ):
                        mgr = PackageManager.from_mapping_entry(manager)
                        commands = list(mgr.render_commands(command_type, specs))
                        text = "\n".join([shlex.join(command) for command in commands])
                        tab.write(f"```\n{text}\n```")
                else:
                    st.write(f"**{text} with `{managers[0]['name']}`:**")
                    mgr = PackageManager.from_mapping_entry(managers[0])
                    commands = list(mgr.render_commands(command_type, specs))
                    text = "\n".join([shlex.join(command) for command in commands])
                    st.write(f"```\n{text}\n```")
            with st.expander("Raw data"):
                st.code(json.dumps(m, indent=2), language="json")
        else:
            st.write("Not available in this ecosystem.")
        st.write("---")
# Identifier detail page
elif purl:
    st.query_params.clear()
    st.query_params.id = purl
    if purl in REGISTRY:
        st.write(f"### `{purl}`")
        render_description(REGISTRY[purl])
        render_urls(REGISTRY[purl])
        if alias_of := REGISTRY.alias_of(purl):
            st.write("**↪️ Alias of:**")
            st.button(
                alias_of,
                key=f"{purl}-{alias_of}-alias-of",
                on_click=goto,
                kwargs={"id": alias_of},
                icon="🔗",
            )
        if provides := REGISTRY.provides(purl):
            st.write("**📤 Provides:**")
            for prov in provides:
                st.button(
                    prov,
                    key=f"{purl}-{prov}",
                    on_click=goto,
                    kwargs={"id": prov},
                    icon="🔗",
                )
    if aliases := [other for other in REGISTRY if REGISTRY.alias_of(other) == purl]:
        st.write("**↩️ Aliases:**")
        for alias in aliases:
            st.button(
                alias,
                key=f"{purl}-{alias}-alias",
                on_click=goto,
                kwargs={"id": alias},
                icon="🔗",
            )
    if provided_by := [other for other in REGISTRY if purl in REGISTRY.provides(other)]:
        st.write("**📥 Provided by:**")
        for prov in provided_by:
            st.button(
                prov,
                key=f"{purl}-{prov}-by",
                on_click=goto,
                kwargs={"id": prov},
                icon="🔗",
            )
    if available_ecos := [
        eco
        for eco in ecosystems()
        if list(mapping_for(eco).iter_by_id(purl, only_mapped=True))
    ]:
        st.write("**📍 Mappings found for:**")
        for eco in available_ecos:
            st.button(
                mapping_for(eco).name,
                key=f"{purl}-{eco}",
                on_click=goto,
                kwargs={"id": purl, "ecosystem": eco},
                icon="🔗",
            )
elif ecosystem:
    st.query_params.clear()
    st.query_params.ecosystem = ecosystem
    full_mapping = mapping_for(ecosystem)
    st.write(f"# {full_mapping.get('name') or ecosystem}")
    render_description(full_mapping)
    all_mappings = list(full_mapping.iter_all())
    filled_mappings, empty_mappings = [], []
    for m in all_mappings:
        if any(deps for deps in m.get("specs").values()):
            filled_mappings.append(m)
        else:
            empty_mappings.append(m)
    unique_ids = list(dict.fromkeys([m["id"] for m in filled_mappings]))
    st.write(
        f"Found **{len(all_mappings)}** mapping entries, "
        f"of which **{len(filled_mappings)}** are fully specified, "
        f"which correspond to **{len(unique_ids)}** unique IDs:"
    )
    for m in unique_ids:
        st.button(
            m,
            key=m,
            on_click=goto,
            kwargs={"id": m, "ecosystem": ecosystem},
            icon="🔗",
        )
    if empty_mappings:
        st.write(f"The following **{len(empty_mappings)}** entries are not mapped:")
        with st.expander("Not mapped"):
            for m in empty_mappings:
                st.button(
                    m["id"],
                    key=m["id"],
                    on_click=goto,
                    kwargs={"id": m["id"]},
                    icon="🔗",
                )
# All identifiers list
else:
    st.query_params.clear()
    # One tab per PURL type, starting with these two
    canonical = {"generic": [], "virtual": []}
    for id_ in REGISTRY:
        if REGISTRY.is_canonical(id_):
            purl_type = id_.removeprefix("pkg:").partition("/")[0]
            canonical.setdefault(purl_type, []).append(id_)
    count = sum(len(ids) for ids in canonical.values())
    st.write("# Canonical identifiers")
    st.write(
        f"We found {count} canonical definitions. "
        "Non-canonical definitions are listed in the dropdown menu by the sidebar."
    )
    tabs = dict(
        zip(
            canonical,
            st.tabs(
                [
                    f"{purl_type.capitalize()} ({len(ids)})"
                    for purl_type, ids in canonical.items()
                ]
            ),
        )
    )
    for tab, values in canonical.items():
        with tabs[tab]:
            for id_ in values:
                st.write(f"## `{id_}`")
                render_description(REGISTRY[id_])
                render_urls(REGISTRY[id_])
                st.button(
                    "View details",
                    key=id_,
                    on_click=goto,
                    kwargs={"id": id_},
                    icon="➕",
                )
