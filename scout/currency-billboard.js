//存款-外匯匯率

function clickTrack(en, cn, st) {
    let sitecoreGA4 = new SitecoreGA4();
    sitecoreGA4.data.event = en;
    sitecoreGA4.data.click_name = cn;
    sitecoreGA4.data.user_env = "web";

    if (st) {
        sitecoreGA4.data.content_section_title = st;
    }

    sitecoreGA4.pushData();
}

//KV
$("a[data-kv-btn]").on("click", function () {
    clickTrack("content_kv_click",
        $(this).find("p").text().trim());
})

// Tab
$('a[data-ga-tab-click]').on('click', function () {
    clickTrack('content_tab', $(this).find('p').text().trim());
})

//廣告板位
$('a[data-ga-mg-link]').on('click', function () {
    clickTrack('content_ad_click', $(this).find('span').text().trim(), $(this).closest('div.cubre-m-marketGraphic').find('div[data-ga-mg-title]').text().trim());
})