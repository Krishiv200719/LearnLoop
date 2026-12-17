import os
import subprocess
import sys

import pandas as pd
import streamlit as st

import data
from data import core

data.page_header(
    "Tests & quality",
    "The progression rules were built **test-first**. This page runs the real test suite and shows the quality "
    "metrics from the comparable build given in the case study.")

q = core.quality_metrics()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Defects before release", core.DEFECTS_PRE, border=True)
c2.metric("Defects after release", core.DEFECTS_POST, border=True)
c3.metric("Defect density", f"{q['pre_density']}/KLOC", border=True, help="47 ÷ 24 KLOC, before release.")
c4.metric("DRE", f"{q['dre']:.0f}%", border=True, help="47 ÷ (47 + 3).")
st.markdown(f'<p class="ll-note">Escaped density {q["post_density"]}/KLOC (3 ÷ 24); total density '
            f'{q["total_density"]}/KLOC (50 ÷ 24).</p>', unsafe_allow_html=True)

st.subheader("Run the tests")
st.caption("Runs `python -m unittest test_learnloop` and `behave features` in the prototype folder.")
if st.button("Run all tests", type="primary", icon=":material/play_arrow:"):
    proto = os.path.join(data.ROOT, "prototype")
    with st.spinner("Running…"):
        u = subprocess.run([sys.executable, "-m", "unittest", "test_learnloop", "-v"], cwd=proto,
                           capture_output=True, text=True)
        beh = os.path.join(os.path.dirname(sys.executable), "behave")
        b = subprocess.run([beh if os.path.exists(beh) else "behave", "features", "-f", "progress"], cwd=proto,
                           capture_output=True, text=True)
    rows = []
    for line in u.stderr.splitlines():
        if line.startswith("test_TC"):
            name, rest = line.split(" (", 1)
            cls = rest.split(".")[-1].split(")")[0]
            rows.append({"Test": "TC-" + name[7:9], "Name": name[10:].replace("_", " "), "Group": cls,
                         "Result": "Pass" if line.endswith("ok") else "Fail"})
    res = pd.DataFrame(rows).sort_values("Test")
    n_ok = int((res["Result"] == "Pass").sum())
    (st.success if n_ok == len(res) else st.error)(f"Unit tests: {n_ok} of {len(res)} passed.",
                                                   icon=":material/check_circle:")
    summary = [l for l in b.stdout.splitlines() if "passed" in l]
    (st.success if b.returncode == 0 else st.error)("BDD: " + "; ".join(summary), icon=":material/check_circle:")
    st.dataframe(res, hide_index=True, width="stretch", height=360)

st.subheader("Test pyramid proposal")
pyr = pd.DataFrame(core.pyramid_counts(), columns=["Layer", "Share %", "≈ Tests"])
a, b = st.columns([1, 1.2], gap="large")
a.dataframe(pyr, hide_index=True, width="stretch")
b.image(os.path.join(data.DIAGRAMS, "test_pyramid.png"))
