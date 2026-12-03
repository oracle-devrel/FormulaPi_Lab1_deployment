# Import and configure the LiveLaps APEX application

Estimated time: 30-45 minutes. Complete Lab 1 first. You need an APEX workspace mapped to the schema that owns LAPTIME, on **Oracle Autonomous AI Database 26ai** with **APEX 26.2.1 or newer**.

![Manual APEX application import through App Builder](images/apexlang-workflow.png)

## Task 1: Import the application

1. Download [APEXapps.zip](files/APEXapps.zip). This is an **APEXlang application ZIP** containing `application.apx`, page/shared-component definitions, static files and deployment metadata. Upload the ZIP directly; do not extract it for the App Builder import.
2. Open the `apex_url` stack output and log in to workspace **LIVELAPS**, developer **SIMUSER**, using the schema password supplied in Lab 1, or your configured names. A first-time developer must change their password. Retain that APEX password securely for subsequent logins. Changing the APEX workspace password does not change the database schema password used by ingestion. After signing in, select **LIVELAPS** if the workspace selector is displayed.

   ![Select the LIVELAPS workspace after signing in](images/6APEXWorkspaceLogin.png)

3. Select **App Builder > Import**, upload **APEXapps.zip** as an application export, and keep **Application, Page or Component Export** selected with character set **Unicode UTF-8**. Select **Next**. If **ORDS REST Enabled Schema Required** appears, select **SIMUSER**, retain URL mapping **simuser** (or your configured schema/mapping), and select **REST Enable Schema**. APEXlang import requires a REST-enabled schema associated with the workspace. On **Import Application**, select the Lab 1 parsing schema and an unused application ID, for example **110**. The package default is app **100**, alias **LIVELAPS-100**, workspace **LIVELAPS**, schema **SIMUSER**. Adjust these for your environment. Importing over an existing application replaces its definition.

   ![Current App Builder with the Import action](images/7APEXImport.png)

   ![Import an application package in App Builder](images/4appImport.png)

   ![APEXlang ZIP selected for import](images/4importDrag.png)

4. Review the **Import Application** options. Keep **Run and Build Application** selected, and choose **Auto Assign New Application ID** or **Change Application ID** with an unused ID. The screenshots use temporary validation app **120**. Select **Import Application** and wait for **Application Imported**. The Lab 1 database tables must already exist.

   ![APEXlang import options with parsing schema and application ID](images/4importInstall.png)

   ![Application successfully imported](images/4appInstalled.png)

5. Select **Run Application** and sign in as the configured APEX workspace user.

The application includes Universal Theme **26.2**, compatibility mode **26.1 to 26.2**, authenticated-user authorization on its non-public pages, an accessible driver row header and an empty-results message. Its styling uses the embedded `livelaps.css` and Universal Theme fonts/icons; no external CSS upload is required.

## Task 2: Run and verify

Run the imported application and sign in with the configured APEX workspace user.

![LiveLaps application sign-in](images/5logIn.png)

Choose a **Track**, **Game version** and optional **Gamehost**, then select **Apply filters**. Changing a control does not submit the page until the button is pressed. The default game year is **2022**; select **2021** for that decoder's data.

With no valid matching laps, the report displays **No valid laps match these filters.** Complete Lab 2's replay or drive a valid lap to populate the report.

![Leaderboard with no matching laps](images/5dashboardVanila.png)

![Leaderboard populated with synthetic validation laps](images/5dashboardWithData.png)

The leaderboard query:

- Filters by track, game version and optional gamehost; excludes invalid laps and zero/negative times.
- Ranks laps globally and within each gamehost/session. Tied times share position; host/session/lap/ID stabilize their display order.
- Shows the gap from the fastest lap and interval from the previous displayed lap. Minutes continue beyond an hour and decimal formatting is independent of database NLS settings.
- Uses gamehost as the driver label. The lab model has no driver-registration relationship; the team code `rbr` is illustrative.
- Keeps report data HTML-escaped.

Check login/logout, empty results, both supported game years, multiple hosts and tied lap times. Test a desktop viewport and a narrow mobile viewport: controls should stack and the report should scroll horizontally without widening the page. Compare displayed values with the readable [leaderboard query](application/leaderboard.sql).

Run **App Builder > Utilities > Advisor** across all pages and resolve any destination-specific findings. Under **Shared Components > Themes > Universal Theme (42)**, confirm the theme is current for the installed APEX release. Autonomous AI Database manages the APEX/ORDS service versions.

The optional live Oracle regression test and local build commands are described in the [README](../README.md#build-and-validate).

## Task 3: Customize the leaderboard

Copy the application in App Builder before experimenting. From the application home page, select **Copy Application**, enter an unused ID and a name, review the summary, then create your workshop copy.

![Identify a separate application copy for customization](images/copyApp.png)

![Review the application-copy options](images/copyApplication.png)

Edit the embedded `livelaps.css` under **Shared Components > Static Application Files**, or use Theme Roller. The application File URLs reference is `#APP_FILES#livelaps.css`.

![Current static application files include the bundled stylesheet and icons](images/staticApplicationFilesView.png)

![Edit the embedded LiveLaps stylesheet](images/cpyCSS.png)

![Application CSS file reference](images/referenceURL.png)

Use report **HTML Expression** templates for layout, keeping dynamic driver/host values escaped. Do not concatenate unescaped telemetry or user values into HTML.

![Driver-column security keeps special-character escaping enabled](images/security.png)


To inspect the report SQL, open **Page 1 > Leaderboard > Source > SQL Query** in Page Designer.

![Current leaderboard query in Page Designer](images/6leaderboardSQLQuery.png)

Export the accepted application through **App Builder > Export/Import > Export**, selecting **Format: APEXlang**. This downloads the application ZIP with its definitions and static files.

## Acknowledgements

Original authors: Stuart Coggins, Wojciech Pluta, Jason Lowe and the Oracle LiveLabs team.
