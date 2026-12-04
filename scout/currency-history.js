this.currencyHis = function () {
    var scope = $('[data-id="currency-history"]');
    var chart = $('.cubre-o-filter__result', scope);
    var excel = $('.cubre-o-filter__action', scope);
    var error = $('.cubre-o-filter__error', scope);
    var submit = $('.cubre-m-button', scope);
    var downloadExcel = $('[data-id="currency-history-download"]', scope);
    var Token = $('input[name="__RequestVerificationToken"]').val();
    var bDate;
    var eDate;

    var init = function () {
        initEvent();
        initDate();
        initDatePicker();
    }

    var initEvent = function () {
        setupEventListener();
        chart.hide();
        excel.hide();
        error.hide();
    }

    var initDate = function () {
        var date = new Date();
        $('#to', scope).val(date.toISOString().split('T')[0].replaceAll('-', '/'));
        date.setDate(date.getDate() - 90)
        $('#from', scope).val(date.toISOString().split('T')[0].replaceAll('-', '/'));
    }

    var initDatePicker = function () {
        var start = new Date('2012/01/01');
        var end = new Date();
        $('#from').datepicker({
            changeMonth: true,
            changeYear: true,
            minDate: start,
            maxDate: end,
            yearRange: start.getFullYear() + ':' + end.getFullYear()
        });

        $('#to').datepicker({
            changeMonth: true,
            changeYear: true,
            minDate: start,
            maxDate: end,
            yearRange: start.getFullYear() + ':' + end.getFullYear()
        });
    }

    var setupEventListener = function () {
        //查詢按鈕
        submit.click(function () {

            if (validate()) {
                // 每次重新查詢都先隱藏結果區塊
                chart.hide();
                excel.hide();
                error.hide();

                getTrendChart();

                $('html,body').animate({
                    scrollTop: $('.cubre-o-filter__result').offset().top
                }, "show");
            }
        });

        //下載Excel
        downloadExcel.click(function () {
            $('#divexcel a').click();
        });

        //自訂區間
        $('[data-range-radio]').on('change', function () {
            if ($(this).data('range-radio') === 'custom') {
                $('[data-range-input]').removeClass('cubre-u-hidden');
            } else {
                $('[data-range-input]').addClass('cubre-u-hidden');
            }
        });
    }

    //日期檢核
    var validate = function () {

        var result = true;
        if ($('input[name="radioHis"]:checked', scope).val() === 'other') {

            if ($('#from', scope).val() == '') {
                $('#from', scope).parent().parent().addClass('is-error');
                result = false;
            } else {
                $('#from', scope).parent().parent().removeClass('is-error');
            }

            if ($('#to', scope).val() == '') {
                $('#to', scope).parent().parent().addClass('is-error');
                result = false;
            } else {
                $('#to', scope).parent().parent().removeClass('is-error');
            }

            if ($('#from', scope).val() > $('#to', scope).val()) {
                $('#radio_06_warn').text('起日不可大於訖日');
                $('#radio_06', scope).parent().parent().parent().addClass('is-error');
                result = false;
            } else if (
                Math.abs(new Date($('#to', scope).val()) - new Date($('#from', scope).val())) / (1000 * 3600 * 24) > 365 * 5
            ) {
                $('#radio_06_warn').text('查詢期間請於5年內');
                $('#radio_06', scope).parent().parent().parent().addClass('is-error');
                result = false;
            } else {
                $('#radio_06', scope).parent().parent().parent().removeClass('is-error');
            }
        } else {
            $('#radio_06', scope).parent().parent().parent().removeClass('is-error');
        }
        return result;
    }

    //AJAX
    var getTrendChart = function () {

        var dataSource;
        var currency = $('#select01-2');
        var currencydata = currency.val(); // 幣別選項代碼
        var currencyTitle = $.prototype.text.call(currency.find('option:selected')); // 幣別選項文字

        //取得日期
        getDatePeriod();

        var data = {
            currency: currencydata.substr(0, 3), // e.g. USD3 => USD
            curr_type: currencydata.substr(3, 1), // e.g. USD3 => 3
            from_date: bDate,
            to_date: eDate,
            Token: Token,
        }

        $.ajax({
            type: 'POST',
            url: '/CathayBK/Web/service/ForiegnHisRateService.ashx',
            cache: false,
            data: data,
            success: function (response) {
                dataSource = response;
                if (dataSource.length <= 0) {
                    // 無資料不顯示
                    error.show();
                } else {
                    //資料時間
                    $.prototype.html.call($('[data-id="datePeriod"]'), bDate + " - " + eDate);
                    //走勢圖
                    createChart(dataSource);
                    //明細列表
                    createTable(dataSource, currencyTitle, currencydata);
                    //Excel
                    createExcel(dataSource, currencyTitle);
                }
            },
            error: function (jqXHR) {
                // 無資料不顯示
                error.show();
            }
        });
    }

    //畫圖
    var createChart = function (dataSource) {

        function getOption(fieldName) {
            var data = [];

            for (var i = 0; i < dataSource.length; i++) {
                if (fieldName == 'sell') {
                    data.push([new Date(dataSource[i].CurDate.split("/").join("-")).getTime(), Number(dataSource[i].SellRate)]);
                }

                if (fieldName == 'buy') {
                    data.push([new Date(dataSource[i].CurDate.split("/").join("-")).getTime(), Number(dataSource[i].BuyRate)]);
                }
            }

            return {
                name: name,
                type: 'spline',
                data: data
            };
        }
        //走勢圖
        Highcharts.setOptions({
            lang: {
                rangeSelectorFrom: '自訂',
                rangeSelectorTo: '~'
            }
        });
        Highcharts.stockChart('highchart-container', {
            credits: {
                enabled: false
            },
            chart: {
                margin: [0, 35, 15, 0],
                height: '595px',
                style: {
                    fontFamily: '"Microsoft JhengHei",Arial,Helvetica,sans-serif'
                }
            },
            colors: ['#26a862', '#ffa400'],
            rangeSelector: {
                height: 60,
                buttonSpacing: 15,
                buttonTheme: {
                    fill: '#eeeeee',
                    stroke: 'none',
                    r: 3,
                    padding: 3,
                    width: 51,
                    style: {
                        fontSize: '14px',
                        color: '#333333'
                    },
                    states: {
                        hover: {},
                        select: {
                            fill: '#ebf7e8',
                            style: {
                                color: '#333333'
                            }
                        },
                        disabled: {
                            style: {
                                color: '#bebebe'
                            }
                        }
                    }
                },
                buttons: [
                    {
                    type: 'month',
                    count: 1,
                    text: '1個月'
                }, {
                    type: 'month',
                    count: 3,
                    text: '3個月'
                }, {
                    type: 'month',
                    count: 6,
                    text: '6個月'
                }, {
                    type: 'year',
                    count: 1,
                    text: '1年'
                }, {
                    type: 'year',
                    count: 3,
                    text: '3年'
                }, {
                    type: 'year',
                    count: 5,
                    text: '5年'
                }, {
                    type: 'all',
                    text: '全部'
                }],
                inputBoxBorderColor: '#bebebe',
                inputBoxWidth: 92,
                inputBoxHeight: 22,
                inputDateFormat: '%Y/%m/%d',
                inputStyle: {
                    fontSize: '14px',
                    color: '#555555'
                },
                labelStyle: {
                    fontSize: '14px',
                    color: '#888888'
                },
                selected: 6
            },
            tooltip: {
                padding: 10,
                style: {
                    width: '200px',
                    fontSize: '16px'
                },
                borderWidth: 2,
                valueDecimals: 4,
                shared: false,
                useHTML: true,
                formatter: function formatter() {
                    var s = [];
                    s.push('');
                    this.points.forEach(function (point) {
                        s.push('<div class="cubre-m-chartTooltip"><span class="' + 'cubre-m-chartTooltip__cube"' + ' style="background-color:' + point.color + '"></span> ' + '<b>' + Highcharts.dateFormat('%Y/%m/%d ', point.x) + '</b>' + '(' + point.y + ')<div>');
                    });
                    return s;
                }
            },
            xAxis: {
                dateTimeLabelFormats: {
                    minute: '%Y/%m/%d<br/>%H:%M',
                    hour: '%Y/%m/%d<br/>%H:%M',
                    day: '%Y/%m/%d',
                    week: '%Y/%m/%d',
                    month: '%Y-%m',
                    year: '%Y'
                },
                labels: {
                    style: {
                        fontSize: '12px',
                        color: '#888888'
                    }
                }
            },
            yAxis: {
                labels: {
                    style: {
                        fontSize: '12px',
                        color: '#888888'
                    }
                },
                title: {
                    text: '元(新臺幣)',
                    style: {
                        fontSize: '14px',
                        color: '#888888'
                    },
                    x: 10
                }
            },
            series: [getOption('sell'), getOption('buy')],
            navigator: {
                margin: 60
            },
            exporting: {
                buttons: {
                    contextButton: {
                        enabled: false
                    }
                }
            },
            responsive: {
                rules: [{
                    condition: {
                        maxWidth: 500
                    },
                    chartOptions: {
                        chart: {
                            margin: [0, 25, 15, 0],
                            height: '470px'
                        },
                        rangeSelector: {
                            height: 80,
                            inputPosition: {
                                align: 'left'
                            }
                        },
                        yAxis: {
                            title: {
                                x: 0
                            }
                        },
                        navigator: {
                            margin: 40
                        }
                    }
                }]
            }
        });

        chart.show();
        excel.show();
    }

    //明細
    var createTable = function (dataSource, currencyTitle, currencydata) {

        var htmlDetail = '';
        dataSource.forEach(function (e) {
            htmlDetail += '<tr>';
            htmlDetail += '<td><div class="cubre-m-rateTable__name">' + e.CurDate + '</div></td>';
            htmlDetail += '<td><div>' + e.BuyRate + '</div></td>';
            htmlDetail += '<td><div>' + e.SellRate + '</div></td>';
            htmlDetail += '</tr>';
        });

        $('[data-id="currency-history-tbody"]').html(htmlDetail);
        $.prototype.html.call($('.cubre-m-currency__name', scope), currencyTitle);
        $('.cubre-m-currency__img', scope).find('img').attr("src", "/CathayBK/WEB/common/images/flag/" + currencydata.substr(0, 3) + ".svg");;

    }

    var createExcel = function (dataSource, currencyTitle) {

        var htmlExcelTitle = "<tr><th width='20%'>日期<span class='en'>Date</span></th><th width='30%'>外幣幣別<span class='en'>Currency</span></th><th width='25%' class='t_align_right'>買進匯率<span class='en'>We buy</span></th><th width='25%' class='t_align_right'>賣出匯率<span class='en'>We Sell</span></th></tr>";
        var htmlExcel = '';
        dataSource.forEach(function (e) {
            htmlExcel += "<tr>";
            htmlExcel += "<td>" + e.CurDate + "</td>";
            htmlExcel += "<td><i class='icon_currency' style='" + e.CurIcon + "'></i>";
            htmlExcel += currencyTitle + "</td>";
            htmlExcel += "<td class='t_align_right'>" + e.BuyRate + "</td>";
            htmlExcel += "<td class='t_align_right'>" + e.SellRate + "</td>";
        });

        var oTable = $('#excel').DataTable(); // get the DataTable
        oTable.destroy();
        $('#excel thead').html(htmlExcelTitle);
        $('#excel tbody').html(htmlExcel);
        $('#excel').DataTable({
            paging: false,
            destroy: true,
            searching: false,
            dom: 'Bfrtip',
            buttons: [{
                extend: 'excelHtml5',
                title: 'rate',
            }]
        });
    }

    //日期轉換
    var getDatePeriod = function () {

        var QryPeriod = $('input[name="radioHis"]:checked', scope).val();

        let yesterday = new Date(new Date().setDate(new Date().getDate() - 1));

        // 日期轉字串
        DateToString = function (date) {
            return date.getFullYear() + "/" + (date.getMonth() + 1 > 9 ? (date.getMonth() + 1) : "0" + (date.getMonth() + 1)) + "/" + (date.getDate() > 9 ? (date.getDate()) : "0" + (date.getDate()));
        }

        switch (QryPeriod) {
            case '1M':
                eDate = DateToString(yesterday);
                bDate = DateToString(new Date(yesterday.setMonth(yesterday.getMonth() - 1)));
                break;
            case '3M':
                eDate = DateToString(yesterday);
                bDate = DateToString(new Date(yesterday.setMonth(yesterday.getMonth() - 3)));
                break;
            case '6M':
                eDate = DateToString(yesterday);
                bDate = DateToString(new Date(yesterday.setMonth(yesterday.getMonth() - 6)));
                break;
            case '1Y':
                eDate = DateToString(yesterday);
                bDate = DateToString(new Date(yesterday.setFullYear(yesterday.getFullYear() - 1)));
                break;
            case 'other':
                bDate = $('#from', scope).val();
                eDate = $('#to', scope).val();
                break;
        }
    }

    $(function () {
        init();
    });
}

var currencyHis = new currencyHis();