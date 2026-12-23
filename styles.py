div[data-testid="stRadio"] > div {
    display: grid !important;
    grid-template-columns: repeat(5, 1fr) !important;
    background: #0b0e14;
    padding: 4px;
    border-radius: 14px;
    border: 1px solid rgba(212, 175, 55, 0.35);
    gap: 3px;
}
div[data-testid="stRadio"] label {
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 7px 2px !important;
    margin: 0 !important;
    border-radius: 10px !important;
    border: 1px solid transparent !important;
    cursor: pointer !important;
}
div[data-testid="stRadio"] label > div:first-child {
    display: none !important;
}
div[data-testid="stRadio"] label p {
    font-size: 11.5px !important;
    font-weight: 700 !important;
    line-height: 1.2 !important;
    text-align: center !important;
    white-space: nowrap !important;
    margin: 0 !important;
}
div[data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(135deg, #7f1d1d 0%, #450a0a 100%) !important;
    border: 1px solid #d4af37 !important;
}
div[data-testid="stRadio"] label:has(input:checked) p {
    color: #fde68a !important;
}
