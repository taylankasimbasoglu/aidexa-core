<#import "template.ftl" as layout>
<#import "gorsel.ftl" as gorsel>
<@layout.registrationLayout displayMessage=!messagesPerField.existsError('totp') adimBasligi=true; section>
    <#if section="header">
        ${msg("loginOtpOneTime")}
    <#elseif section="form">
        <p class="aidexa-subtitle">Telefonunuzdaki doğrulama uygulamasında görünen 6 haneli şifreyi yazın.</p>
        <form id="kc-otp-login-form" class="${properties.kcFormClass!}" onsubmit="login.disabled = true; return true;" action="${url.loginAction}"
            method="post">
            <#if otpLogin.userOtpCredentials?size gt 1>
                <div class="${properties.kcFormGroupClass!}">
                    <div class="${properties.kcInputWrapperClass!}">
                        <#list otpLogin.userOtpCredentials as otpCredential>
                            <input id="kc-otp-credential-${otpCredential?index}" class="${properties.kcLoginOTPListInputClass!}" type="radio" name="selectedCredentialId" value="${otpCredential.id}" <#if otpCredential.id == otpLogin.selectedCredentialId>checked="checked"</#if>>
                            <label for="kc-otp-credential-${otpCredential?index}" class="${properties.kcLoginOTPListClass!}" tabindex="${otpCredential?index}">
                                <span class="${properties.kcLoginOTPListItemHeaderClass!}">
                                    <span class="${properties.kcLoginOTPListItemIconBodyClass!}">
                                      <i class="${properties.kcLoginOTPListItemIconClass!}" aria-hidden="true"></i>
                                    </span>
                                    <span class="${properties.kcLoginOTPListItemTitleClass!}">${otpCredential.userLabel}</span>
                                </span>
                            </label>
                        </#list>
                    </div>
                </div>
            </#if>

            <div class="${properties.kcFormGroupClass!}">
                <div class="${properties.kcLabelWrapperClass!}">
                    <label for="otp" class="${properties.kcLabelClass!}">${msg("loginOtpOneTime")}</label>
                </div>

            <div class="${properties.kcInputWrapperClass!}">
                <div class="aidexa-kod">
                <input id="otp" name="otp" autocomplete="one-time-code" type="text" inputmode="numeric" class="${properties.kcInputClass!}"
                       <#if messagesPerField.existsError('totp')>aria-describedby="input-error-otp-code"</#if>
                       autofocus aria-invalid="<#if messagesPerField.existsError('totp')>true</#if>"
                       dir="ltr" />
                <div class="aidexa-haneler" aria-hidden="true"><@gorsel.haneler/></div>
                </div>

                <#if messagesPerField.existsError('totp')>
                    <span id="input-error-otp-code" class="${properties.kcInputErrorMessageClass!}"
                          aria-live="polite">
                        ${kcSanitize(messagesPerField.get('totp'))?no_esc}
                    </span>
                </#if>
            </div>
        </div>

            <div class="${properties.kcFormGroupClass!}">
                <div id="kc-form-options" class="${properties.kcFormOptionsClass!}">
                    <div class="${properties.kcFormOptionsWrapperClass!}">
                    </div>
                </div>

                <@gorsel.hat/>
                <div id="kc-form-buttons" class="${properties.kcFormButtonsClass!}">
                    <input
                        class="${properties.kcButtonClass!} ${properties.kcButtonPrimaryClass!} ${properties.kcButtonBlockClass!} ${properties.kcButtonLargeClass!}"
                        name="login" id="kc-login" type="submit" value="Doğrula ve Giriş Yap" />
                </div>
            </div>
        </form>
        <a class="aidexa-geri" href="${url.loginRestartFlowUrl}">Başka hesapla giriş yap</a>
        <div class="aidexa-support"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 14v-3a9 9 0 0 1 18 0v3M3 13h3v7H4a1 1 0 0 1-1-1zM21 13h-3v7h2a1 1 0 0 0 1-1zM18 20c0 2-3 2-6 2"/></svg><div><strong>Telefonunuza ulaşamıyor musunuz?</strong><p>Kurumunuzun sistem yöneticisiyle iletişime geçin.</p></div></div>
        <script src="${url.resourcesPath}/js/short-address.js" defer></script>
    </#if>
</@layout.registrationLayout>
