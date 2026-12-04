import streamlit as st

from components.branding import PAGE_ICON

st.set_page_config(
    page_title="Network AI",
    page_icon=PAGE_ICON,
    layout="wide",
)

_NAV_ICON = ":material/neurology:"  # technical brain (st.Page icons can't be image paths)

pg = st.navigation(
    [
        st.Page("home_content.py", title="Main", default=True, icon=_NAV_ICON),
        st.Page("pages/02_Network_Status.py", title="Network Status", icon=_NAV_ICON),
        st.Page("pages/03_Network_Tools.py", title="Network Tools", icon=_NAV_ICON),
        st.Page("pages/07_Cloud.py", title="Cloud", icon=_NAV_ICON),
        st.Page("pages/08_Incidents.py", title="Incidents", icon=_NAV_ICON),
        st.Page("pages/04_Chat.py", title="Chat", icon=_NAV_ICON),
        st.Page("pages/09_Drawbridge.py", title="Drawbridge", icon=_NAV_ICON),
        st.Page("pages/05_Topology_D2.py", title="Topology D2 (older)", icon=_NAV_ICON),
        st.Page("pages/06_Solution_Diagram.py", title="Solution Diagram", icon=_NAV_ICON),
    ]
)
pg.run()
