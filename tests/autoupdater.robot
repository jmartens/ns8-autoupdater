*** Settings ***
Library           SSHLibrary
Suite Setup       Setup Suite
Suite Teardown    Teardown Suite

*** Variables ***
${IMAGE_URL}      ghcr.io/jmartens/autoupdater:latest
${MODULE_ID}      ${EMPTY}
${IS_DEBIAN}      ${False}

*** Test Cases ***
Check if autoupdater is installed correctly
    ${output} =    Run Task    module/${MODULE_ID}/get-configuration
    Should Be Equal As Strings    ${output['mail_module']}    smarthost
    Should Be Equal As Strings    ${output['notify_email']}    ${EMPTY}
    Should Be Equal    ${output['os_updates']}    ${True}
    Should Be Equal    ${output['ns8_updates']}    ${False}
    Should Be Equal As Strings    ${output['schedule_time']}    01:00
    Should Be Equal As Strings    ${output['random_delay']}    10m
    Should Be Equal As Strings    ${output['update_mode']}    download
    Should Not Be Empty    ${output['available_mail_modules']}

Configure autoupdater in download-only mode
    ${payload} =    Set Variable    {"mail_module":"smarthost","notify_email":"","os_updates":true,"ns8_updates":false,"schedule_time":"01:00","random_delay":"10m","update_mode":"download"}
    Run Task    module/${MODULE_ID}/configure-module    ${payload}

    IF    ${IS_DEBIAN}
        ${auto_conf} =    Execute Command    cat /etc/apt/apt.conf.d/20auto-upgrades
        Should Contain    ${auto_conf}    APT::Periodic::Download-Upgradeable-Packages "1";
        Should Contain    ${auto_conf}    APT::Periodic::Unattended-Upgrade "0";

        ${local_conf} =    Execute Command    cat /etc/apt/apt.conf.d/52unattended-upgrades-local
        Should Contain    ${local_conf}    Unattended-Upgrade::Automatic-Reboot "false";
        Should Contain    ${local_conf}    Unattended-Upgrade::Mail "";

        ${override_conf} =    Execute Command    cat /etc/systemd/system/apt-daily-upgrade.timer.d/override.conf
        Should Contain    ${override_conf}    OnCalendar=
        Should Contain    ${override_conf}    OnCalendar=*-*-* 01:00
        Should Contain    ${override_conf}    RandomizedDelaySec=10m

        ${os_timer_active} =    Execute Command    systemctl is-active apt-daily-upgrade.timer
        Should Be Equal As Strings    ${os_timer_active}    active
    ELSE
        ${dnf_conf} =    Execute Command    cat /etc/dnf/automatic.conf
        Should Contain    ${dnf_conf}    download_updates = yes
        Should Contain    ${dnf_conf}    apply_updates = no
        Should Contain    ${dnf_conf}    reboot = never
        Should Contain    ${dnf_conf}    emit_via = stdio

        ${override_conf} =    Execute Command    cat /etc/systemd/system/dnf-automatic.timer.d/override.conf
        Should Contain    ${override_conf}    OnCalendar=
        Should Contain    ${override_conf}    OnCalendar=*-*-* 01:00
        Should Contain    ${override_conf}    RandomizedDelaySec=10m

        ${os_timer_active} =    Execute Command    systemctl is-active dnf-automatic.timer
        Should Be Equal As Strings    ${os_timer_active}    active
    END

    ${ns8_timer_active} =    Execute Command    systemctl is-active ns8-autoupdater-core.timer || true
    Should Be Equal As Strings    ${ns8_timer_active}    inactive

Configure autoupdater in apply and reboot mode
    ${payload} =    Set Variable    {"mail_module":"smarthost","notify_email":"admin@example.com","os_updates":true,"ns8_updates":true,"schedule_time":"02:30","random_delay":"15m","update_mode":"reboot"}
    Run Task    module/${MODULE_ID}/configure-module    ${payload}

    IF    ${IS_DEBIAN}
        ${auto_conf} =    Execute Command    cat /etc/apt/apt.conf.d/20auto-upgrades
        Should Contain    ${auto_conf}    APT::Periodic::Unattended-Upgrade "1";

        ${local_conf} =    Execute Command    cat /etc/apt/apt.conf.d/52unattended-upgrades-local
        Should Contain    ${local_conf}    Unattended-Upgrade::Automatic-Reboot "true";
        Should Contain    ${local_conf}    Unattended-Upgrade::Mail "admin@example.com";

        ${override_conf} =    Execute Command    cat /etc/systemd/system/apt-daily-upgrade.timer.d/override.conf
        Should Contain    ${override_conf}    OnCalendar=*-*-* 02:30
        Should Contain    ${override_conf}    RandomizedDelaySec=15m

        ${os_timer_active} =    Execute Command    systemctl is-active apt-daily-upgrade.timer
        Should Be Equal As Strings    ${os_timer_active}    active
    ELSE
        ${dnf_conf} =    Execute Command    cat /etc/dnf/automatic.conf
        Should Contain    ${dnf_conf}    download_updates = yes
        Should Contain    ${dnf_conf}    apply_updates = yes
        Should Contain    ${dnf_conf}    reboot = when-needed
        Should Contain    ${dnf_conf}    emit_via = stdio,command_email
        Should Contain    ${dnf_conf}    email_to = admin@example.com

        ${override_conf} =    Execute Command    cat /etc/systemd/system/dnf-automatic.timer.d/override.conf
        Should Contain    ${override_conf}    OnCalendar=*-*-* 02:30
        Should Contain    ${override_conf}    RandomizedDelaySec=15m

        ${os_timer_active} =    Execute Command    systemctl is-active dnf-automatic.timer
        Should Be Equal As Strings    ${os_timer_active}    active
    END

    ${ns8_timer_active} =    Execute Command    systemctl is-active ns8-autoupdater-core.timer
    Should Be Equal As Strings    ${ns8_timer_active}    active

    ${core_svc} =    Execute Command    cat /etc/systemd/system/ns8-autoupdater-core.service
    Should Contain    ${core_svc}    SyslogIdentifier=${MODULE_ID}

    IF    ${IS_DEBIAN}
        ${os_svc_override} =    Execute Command    cat /etc/systemd/system/apt-daily-upgrade.service.d/override.conf
    ELSE
        ${os_svc_override} =    Execute Command    cat /etc/systemd/system/dnf-automatic.service.d/override.conf
    END
    Should Contain    ${os_svc_override}    SyslogIdentifier=${MODULE_ID}

    ${status} =    Run Task    module/${MODULE_ID}/get-status
    Should Be Equal    ${status['timers']['os_updates']['installed']}    ${True}
    Should Be Equal    ${status['timers']['os_updates']['active']}    ${True}
    Should Be Equal    ${status['timers']['ns8_updates']['installed']}    ${True}
    Should Be Equal    ${status['timers']['ns8_updates']['active']}    ${True}

Take screenshots
    [Tags]    ui
    Import Library    Browser
    New Browser    chromium    headless=True
    New Context    ignoreHTTPSErrors=True
    New Page    https://${NODE_ADDR}/cluster-admin/
    Fill Text    text="Username"    admin
    Click    button >> text="Continue"
    Fill Text    text="Password"    Nethesis,1234
    Click    button >> text="Log in"
    Wait For Elements State    css=#main-content    visible    timeout=15s
    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${MODULE_ID}
    Wait For Elements State    iframe >>> h2 >> text="Status"    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/1._Status.png
    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${MODULE_ID}?page=settings
    Wait For Elements State    iframe >>> h2 >> text="Settings"    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/2._Settings.png
    Close Browser

Remove autoupdater module cleanly
    ${rc} =    Execute Command    remove-module --no-preserve ${MODULE_ID}    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0
    ${ns8_timer_exists} =    Execute Command    test -f /etc/systemd/system/ns8-autoupdater-core.timer && echo yes || echo no
    Should Be Equal As Strings    ${ns8_timer_exists}    no

*** Keywords ***
Run Task
    [Arguments]    ${action}    ${data}=${EMPTY}
    IF    '${data}' == '${EMPTY}'
        ${stdout}    ${stderr}    ${rc} =    Execute Command    api-cli run ${action}    return_rc=True    return_stdout=True    return_stderr=True
    ELSE
        ${stdout}    ${stderr}    ${rc} =    Execute Command    api-cli run ${action} --data '${data}'    return_rc=True    return_stdout=True    return_stderr=True
    END
    Should Be Equal As Integers    ${rc}    0    msg=${stderr}
    ${parsed} =    Evaluate    json.loads($stdout) if $stdout.strip() else {}    modules=json
    RETURN    ${parsed}

Setup Suite
    ${rc} =    Execute Command    command -v apt-get >/dev/null 2>&1    return_rc=True    return_stdout=False
    IF    ${rc} == 0
        Set Suite Variable    ${IS_DEBIAN}    ${True}
    END
    ${output}    ${rc} =    Execute Command    add-module ${IMAGE_URL} 1    return_rc=True
    Should Be Equal As Integers    ${rc}    0
    &{out} =    Evaluate    ${output}
    Set Suite Variable    ${MODULE_ID}    ${out.module_id}

Teardown Suite
    Run Keyword And Ignore Error    Execute Command    remove-module --no-preserve ${MODULE_ID}
