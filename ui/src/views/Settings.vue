<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
      </cv-column>
    </cv-row>

    <cv-row v-if="rebootRequired">
      <cv-column>
        <NsInlineNotification
          kind="warning"
          :title="$t('settings.reboot_required_title')"
          :description="$t('settings.reboot_required_description')"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>

    <cv-row v-if="error.getConfiguration">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-configuration')"
          :description="error.getConfiguration"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>

    <cv-row>
      <cv-column>
        <cv-tile light>
          <cv-skeleton-text
            v-if="loading.getConfiguration"
            :paragraph="true"
            :line-count="8"
          />
          <cv-form v-else @submit.prevent="configureModule">
            <!-- Section 1: Operating System Updates -->
            <div class="form-section">
              <h4 class="section-title">
                {{ $t("settings.section_os_updates") }}
              </h4>
              <p class="section-description">
                {{ $t("settings.section_os_updates_description") }}
              </p>

              <NsToggle
                v-model="osUpdates"
                value="osUpdates"
                :label="$t('settings.os_updates_label')"
                :form-item="true"
                :disabled="loading.configureModule"
              >
                <template slot="text-left">{{
                  $t("common.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("common.enabled")
                }}</template>
              </NsToggle>

              <div v-if="osUpdates" class="mg-bottom">
                <label class="bx--label">
                  {{ $t("settings.os_upgrade_type_label") }}
                </label>
                <cv-radio-group :vertical="true">
                  <cv-radio-button
                    v-model="osUpgradeType"
                    name="osUpgradeType"
                    value="security"
                    :label="$t('settings.os_upgrade_type_security')"
                    :disabled="loading.configureModule"
                  />
                  <cv-radio-button
                    v-model="osUpgradeType"
                    name="osUpgradeType"
                    value="all"
                    :label="$t('settings.os_upgrade_type_all')"
                    :disabled="loading.configureModule"
                  />
                </cv-radio-group>
              </div>

              <div v-if="osUpdates" class="mg-bottom">
                <label class="bx--label">
                  {{ $t("settings.update_mode_label") }}
                </label>
                <cv-radio-group :vertical="true">
                  <cv-radio-button
                    v-model="updateMode"
                    name="updateMode"
                    value="download"
                    :label="$t('settings.update_mode_download')"
                    :disabled="loading.configureModule"
                  />
                  <cv-radio-button
                    v-model="updateMode"
                    name="updateMode"
                    value="apply"
                    :label="$t('settings.update_mode_apply')"
                    :disabled="loading.configureModule"
                  />
                  <cv-radio-button
                    v-model="updateMode"
                    name="updateMode"
                    value="reboot"
                    :label="$t('settings.update_mode_reboot')"
                    :disabled="loading.configureModule"
                  />
                </cv-radio-group>
              </div>
            </div>

            <!-- Section 2: NethServer 8 Core & App Updates -->
            <div class="form-section">
              <h4 class="section-title">
                {{ $t("settings.section_ns8_updates") }}
              </h4>
              <p class="section-description">
                {{ $t("settings.section_ns8_updates_description") }}
              </p>

              <NsToggle
                v-model="ns8Updates"
                value="ns8Updates"
                :label="$t('settings.ns8_updates_label')"
                :form-item="true"
                :disabled="loading.configureModule"
              >
                <template slot="text-left">{{
                  $t("common.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("common.enabled")
                }}</template>
              </NsToggle>

              <div v-if="ns8Updates" class="mg-bottom">
                <label class="bx--label">
                  {{ $t("settings.ns8_update_scope_label") }}
                </label>
                <cv-radio-group :vertical="true">
                  <cv-radio-button
                    v-model="ns8UpdateScope"
                    name="ns8UpdateScope"
                    value="all_nodes"
                    :label="$t('settings.ns8_update_scope_all_nodes')"
                    :disabled="!isLeader || loading.configureModule"
                  />
                  <cv-radio-button
                    v-model="ns8UpdateScope"
                    name="ns8UpdateScope"
                    value="local_node"
                    :label="$t('settings.ns8_update_scope_local_node')"
                    :disabled="loading.configureModule"
                  />
                </cv-radio-group>
              </div>

              <NsInlineNotification
                v-if="!isLeader"
                kind="info"
                :title="$t('settings.ns8_update_scope_worker_title')"
                :description="
                  leaderManagesCluster
                    ? $t('settings.ns8_update_scope_synced_description', {
                        leader: leaderNodeId,
                      })
                    : $t('settings.ns8_update_scope_worker_description')
                "
                :showCloseButton="false"
              />

              <NsInlineNotification
                v-if="ns8Updates"
                kind="info"
                :title="$t('settings.ns8_updates_info_title')"
                :description="$t('settings.ns8_updates_info_description')"
                :showCloseButton="false"
              />
            </div>

            <!-- Section 3: Maintenance Window -->
            <div class="form-section">
              <h4 class="section-title">
                {{ $t("settings.section_schedule") }}
              </h4>
              <p class="section-description">
                {{ $t("settings.section_schedule_description") }}
              </p>

              <NsTextInput
                v-model.trim="scheduleTime"
                :label="$t('settings.schedule_time_label')"
                :placeholder="'01:00'"
                :helper-text="$t('settings.schedule_time_helper')"
                :invalid-message="error.schedule_time"
                :disabled="loading.configureModule"
              />

              <NsTextInput
                v-model.trim="randomDelay"
                :label="$t('settings.random_delay_label')"
                :placeholder="'10m'"
                :helper-text="$t('settings.random_delay_helper')"
                :invalid-message="error.random_delay"
                :disabled="loading.configureModule"
              />
            </div>

            <!-- Section 4: Notifications (with inline Test Email button) -->
            <div class="form-section">
              <h4 class="section-title">
                {{ $t("settings.section_notifications") }}
              </h4>
              <p class="section-description">
                {{ $t("settings.section_notifications_description") }}
              </p>

              <NsComboBox
                v-model="mailModule"
                :options="availableMailModules"
                :label="$t('settings.mail_module_label')"
                :title="$t('settings.mail_module_title')"
                :helper-text="$t('settings.mail_module_helper')"
                :disabled="loading.configureModule"
                class="mg-bottom"
              />

              <NsTextInput
                v-model.trim="notifyEmail"
                :label="$t('settings.notify_email_label')"
                :placeholder="$t('settings.notify_email_placeholder')"
                :helper-text="$t('settings.notify_email_helper')"
                :invalid-message="error.notify_email"
                :disabled="loading.configureModule"
                type="email"
              />

              <NsButton
                kind="secondary"
                type="button"
                :icon="Email20"
                :loading="loading.sendTestMail"
                :disabled="
                  !notifyEmail ||
                  loading.configureModule ||
                  loading.sendTestMail
                "
                @click="sendTestMail"
              >
                {{ $t("settings.send_test_mail") }}
              </NsButton>
            </div>

            <NsInlineNotification
              v-if="error.configureModule"
              kind="error"
              :title="$t('action.configure-module')"
              :description="error.configureModule"
              :showCloseButton="false"
            />

            <NsButton
              kind="primary"
              :icon="Save20"
              :loading="loading.configureModule"
              :disabled="loading.configureModule || loading.sendTestMail"
            >
              {{ $t("settings.save") }}
            </NsButton>
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import {
  QueryParamService,
  UtilService,
  TaskService,
  IconService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";

export default {
  name: "Settings",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    QueryParamService,
    PageTitleService,
  ],
  pageTitle() {
    return this.$t("settings.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "settings",
      },
      urlCheckInterval: null,
      mailModule: "smarthost",
      availableMailModules: [],
      notifyEmail: "",
      osUpdates: true,
      osUpgradeType: "security",
      ns8Updates: false,
      ns8UpdateScope: "all_nodes",
      isLeader: true,
      leaderNodeId: "",
      leaderManagesCluster: false,
      scheduleTime: "01:00",
      randomDelay: "10m",
      updateMode: "download",
      rebootRequired: false,
      loading: {
        getConfiguration: false,
        configureModule: false,
        sendTestMail: false,
      },
      error: {
        getConfiguration: "",
        configureModule: "",
        notify_email: "",
        schedule_time: "",
        random_delay: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
  },
  beforeRouteEnter(to, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(to, from, next) {
    clearInterval(this.urlCheckInterval);
    next();
  },
  created() {
    this.getConfiguration();
  },
  methods: {
    async getConfiguration() {
      this.loading.getConfiguration = true;
      this.error.getConfiguration = "";
      const taskAction = "get-configuration";
      const eventId = this.getUuid();

      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getConfigurationAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getConfigurationCompleted
      );

      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        this.error.getConfiguration = this.getErrorMessage(err);
        this.loading.getConfiguration = false;
      }
    },
    getConfigurationAborted() {
      this.error.getConfiguration = this.$t("error.generic_error");
      this.loading.getConfiguration = false;
    },
    getConfigurationCompleted(taskContext, taskResult) {
      const config = taskResult.output;
      this.mailModule = config.mail_module || "smarthost";
      this.availableMailModules = (config.available_mail_modules || []).map(
        (m) => ({
          name: m.value,
          label: m.label,
          value: m.value,
        })
      );
      this.notifyEmail = config.notify_email || "";
      this.osUpdates = Boolean(config.os_updates);
      this.osUpgradeType = config.os_upgrade_type || "security";
      this.ns8Updates = Boolean(config.ns8_updates);
      this.isLeader = config.is_leader !== false;
      this.leaderNodeId = config.leader_node_id || "";
      this.leaderManagesCluster = Boolean(config.leader_manages_cluster);
      this.ns8UpdateScope = config.ns8_update_scope || (this.isLeader ? "all_nodes" : "local_node");
      this.scheduleTime = config.schedule_time || "01:00";
      this.randomDelay = config.random_delay || "10m";
      this.updateMode = config.update_mode || "download";
      this.rebootRequired = Boolean(config.reboot_required);
      this.loading.getConfiguration = false;
    },
    validateConfigureModule() {
      this.clearErrors(this);
      let isValidationOk = true;

      if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(this.scheduleTime)) {
        this.error.schedule_time = this.$t("settings.invalid_schedule_time");
        isValidationOk = false;
      }

      if (!/^\d+[smh]$/.test(this.randomDelay)) {
        this.error.random_delay = this.$t("settings.invalid_random_delay");
        isValidationOk = false;
      }

      return isValidationOk;
    },
    async configureModule() {
      if (!this.validateConfigureModule()) {
        return;
      }

      this.loading.configureModule = true;
      const taskAction = "configure-module";
      const eventId = this.getUuid();

      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.configureModuleAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.configureModuleCompleted
      );

      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            mail_module: this.mailModule,
            notify_email: this.notifyEmail,
            os_updates: this.osUpdates,
            os_upgrade_type: this.osUpgradeType,
            ns8_updates: this.ns8Updates,
            ns8_update_scope: this.ns8UpdateScope,
            schedule_time: this.scheduleTime,
            random_delay: this.randomDelay,
            update_mode: this.updateMode,
          },
          extra: {
            title: this.$t("settings.instance_configuration", {
              instance: this.instanceName,
            }),
            description: this.$t("settings.configuring"),
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        this.error.configureModule = this.getErrorMessage(err);
        this.loading.configureModule = false;
      }
    },
    configureModuleAborted() {
      this.error.configureModule = this.$t("error.generic_error");
      this.loading.configureModule = false;
    },
    configureModuleCompleted() {
      this.loading.configureModule = false;
      this.getConfiguration();
    },
    async sendTestMail() {
      this.clearErrors(this);
      this.loading.sendTestMail = true;
      const taskAction = "send-test-mail";
      const eventId = this.getUuid();

      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.sendTestMailAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.sendTestMailCompleted
      );

      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            mail_module: this.mailModule,
            notify_email: this.notifyEmail,
          },
          extra: {
            title: this.$t("settings.sending_test_mail"),
            description: this.$t("settings.sending_test_mail"),
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        this.error.configureModule = this.getErrorMessage(err);
        this.loading.sendTestMail = false;
      }
    },
    sendTestMailAborted() {
      this.error.configureModule = this.$t("error.generic_error");
      this.loading.sendTestMail = false;
    },
    sendTestMailCompleted() {
      this.loading.sendTestMail = false;
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";

.mg-bottom {
  margin-bottom: $spacing-05;
}

.form-section {
  padding-bottom: $spacing-06;
  margin-bottom: $spacing-06;
  border-bottom: 1px solid $ui-03;
}

.section-title {
  margin-bottom: $spacing-02;
}

.section-description {
  color: $text-02;
  margin-bottom: $spacing-05;
}
</style>
