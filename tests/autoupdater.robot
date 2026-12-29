*** Settings ***
Library           SSHLibrary
Resource          api.resource
Suite Setup       Setup Suite
Suite Teardown    Teardown Suite

*** Variables ***
${IMAGE_URL}      ghcr.io/jmartens/autoupdater:latest
${MODULE_ID}      ${EMPTY}

*** Test Cases ***
Check if autoupdater is installed correctly
    ${output} =    Run task    module/${MODULE_ID}    get-configuration    {}
    Should Be Equal As Strings    ${output['mail_module']}    smarthost
    Should Be Equal As Strings    ${output['notify_email']}    ${EMPTY}
    Should Be Equal    ${output['os_updates']}    ${True}
    Should Be Equal    ${output['ns8_updates']}    ${False}
    Should Be Equal As Strings    ${output['schedule_time']}    01:00
    Should Be Equal As Strings    ${output['random_delay']}    10m
    Should Be Equal As Strings    ${output['update_mode']}    download
    Should Not Be Empty    ${output['available_mail_modules']}

Configure autoupdater in download-only mode
    ${payload} =    Evaluate    {
    ...    'mail_module': 'smarthost',
    ...    'notify_email': '',
    ...    'os_updates': True,
    ...    'ns8_updates': False,
    ...    'schedule_time': '01:00',
    ...    'random_delay': '10m',
    ...    'update_mode': 'download'
    ...    }
    Run task    module/${MODULE_ID}    configure-module    ${payload}

    ${dnf_conf} =    Execute Command    cat /etc/dnf/automatic.conf
    Should Contain    ${dnf_conf}    download_updates = yes
    Should Contain    ${dnf_conf}    apply_updates = no
    Should Contain    ${dnf_conf}    reboot = never
    Should Contain    ${dnf_conf}    emit_via = stdio

    ${override_conf} =    Execute Command    cat /etc/systemd/system/dnf-automatic.timer.d/override.conf
    Should Contain    ${override_conf}    OnCalendar=
    Should Contain    ${override_conf}    OnCalendar=*-*-* 01:00
    Should Contain    ${override_conf}    RandomizedDelaySec=10m

    ${dnf_timer_active} =    Execute Command    systemctl is-active dnf-automatic.timer
    Should Be Equal As Strings    ${dnf_timer_active}    active

    ${ns8_timer_active} =    Execute Command    systemctl is-active ns8-autoupdater-core.timer || true
    Should Be Equal As Strings    ${ns8_timer_active}    inactive

Configure autoupdater in apply and reboot mode
    ${payload} =    Evaluate    {
    ...    'mail_module': 'smarthost',
    ...    'notify_email': 'admin@example.com',
    ...    'os_updates': True,
    ...    'ns8_updates': True,
    ...    'schedule_time': '02:30',
    ...    'random_delay': '15m',
    ...    'update_mode': 'reboot'
    ...    }
    Run task    module/${MODULE_ID}    configure-module    ${payload}

    ${dnf_conf} =    Execute Command    cat /etc/dnf/automatic.conf
    Should Contain    ${dnf_conf}    download_updates = yes
    Should Contain    ${dnf_conf}    apply_updates = yes
    Should Contain    ${dnf_conf}    reboot = when-needed
    Should Contain    ${dnf_conf}    emit_via = stdio,command_email
    Should Contain    ${dnf_conf}    email_to = admin@example.com

    ${override_conf} =    Execute Command    cat /etc/systemd/system/dnf-automatic.timer.d/override.conf
    Should Contain    ${override_conf}    OnCalendar=*-*-* 02:30
    Should Contain    ${override_conf}    RandomizedDelaySec=15m

    ${dnf_timer_active} =    Execute Command    systemctl is-active dnf-automatic.timer
    Should Be Equal As Strings    ${dnf_timer_active}    active

    ${ns8_timer_active} =    Execute Command    systemctl is-active ns8-autoupdater-core.timer
    Should Be Equal As Strings    ${ns8_timer_active}    active

Remove autoupdater module cleanly
    Run task    cluster    remove-module    {"module_id": "${MODULE_ID}", "preserve_data": false}
    ${ns8_timer_exists} =    Execute Command    test -f /etc/systemd/system/ns8-autoupdater-core.timer && echo yes || echo no
    Should Be Equal As Strings    ${ns8_timer_exists}    no

*** Keywords ***
Setup Suite
    ${out} =    Run task    cluster    add-module    {"image": "${IMAGE_URL}", "node": 1}
    Set Suite Variable    ${MODULE_ID}    ${out['module_id']}

Teardown Suite
    Run Keyword And Ignore Error    Run task    cluster    remove-module    {"module_id": "${MODULE_ID}", "preserve_data": false}
