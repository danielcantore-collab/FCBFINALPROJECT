from __future__ import annotations

import pandas as pd
import streamlit as st

try:
    from st_aggrid import AgGrid, DataReturnMode, GridOptionsBuilder, GridUpdateMode
except Exception:  # pragma: no cover - fallback only used when dependency is unavailable.
    AgGrid = None
    DataReturnMode = None
    GridOptionsBuilder = None
    GridUpdateMode = None

from components.procurement_data import excel_bytes


def enterprise_grid(
    df: pd.DataFrame,
    key: str,
    height: int = 420,
    selection: str = "single",
    enable_export: bool = True,
) -> list[dict]:
    if df.empty:
        st.info("No rows match the current filters.")
        return []

    display_df = df.copy()
    for col in display_df.select_dtypes(include=["datetime64[ns]", "datetimetz"]).columns:
        display_df[col] = display_df[col].dt.strftime("%Y-%m-%d")

    if AgGrid is None or GridOptionsBuilder is None:
        st.dataframe(display_df, use_container_width=True, height=height, hide_index=True)
        selected: list[dict] = []
    else:
        builder = GridOptionsBuilder.from_dataframe(display_df)
        builder.configure_default_column(
            sortable=True,
            filter=True,
            resizable=True,
            enableRowGroup=True,
            enablePivot=True,
            enableValue=True,
        )
        builder.configure_pagination(enabled=True, paginationAutoPageSize=False, paginationPageSize=25)
        builder.configure_side_bar()
        builder.configure_selection(selection_mode=selection, use_checkbox=True)
        builder.configure_grid_options(
            enableRangeSelection=True,
            rowGroupPanelShow="always",
            suppressAggFuncInHeader=False,
            animateRows=False,
        )
        options = builder.build()
        response = AgGrid(
            display_df,
            gridOptions=options,
            height=height,
            fit_columns_on_grid_load=False,
            allow_unsafe_jscode=False,
            update_mode=GridUpdateMode.SELECTION_CHANGED,
            data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
            theme="alpine",
            key=key,
        )
        raw_selected = response.get("selected_rows", [])
        if isinstance(raw_selected, pd.DataFrame):
            selected = raw_selected.to_dict("records")
        else:
            selected = list(raw_selected) if raw_selected else []

    if enable_export:
        export_cols = st.columns([0.5, 0.5])
        with export_cols[0]:
            st.download_button(
                "Export filtered CSV",
                data=display_df.to_csv(index=False),
                file_name=f"{key}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with export_cols[1]:
            st.download_button(
                "Export filtered Excel",
                data=excel_bytes(display_df, key),
                file_name=f"{key}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

    return selected
