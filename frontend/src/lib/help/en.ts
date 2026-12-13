import type { HelpTexts } from './types';

export const en: HelpTexts = {
	public: {
		title: 'Help: registration',
		intro:
			'This page explains step by step how to register archers for a tournament and how to register your club.',
		sections: [
			{
				id: 'konto',
				icon: 'signpost-split',
				title: 'Do I need an account?',
				points: [
					'**I want to take part in a tournament or register archers:** No. You only need an e-mail address. Continue with “Register archers”.',
					'**I want to host tournaments with my club:** Yes. Register your club first. Continue with “Register a club”.'
				]
			},
			{
				id: 'anmelden',
				icon: 'person-plus',
				title: 'Register archers',
				intro:
					'This is how you register yourself or others, such as your children or club members.',
				steps: [
					'Open **Tournaments** in the menu and click **Register** next to the tournament. If the organiser gave you a link or QR code, it takes you there directly.',
					'The first time, you are asked for your e-mail address. Enter it and request the sign-in link.',
					'Open the e-mail and click the link. You return to the tournament and are signed in. There is no password.',
					'Add the archer: state federation, membership number, name, year of birth, gender and club. Next time you simply pick the archer from the list.',
					'Choose the **discipline**, for example Recurve. The system works out the competition class from year of birth and gender.',
					'Tick the publication consent and submit the registration. You will receive a confirmation by e-mail.'
				],
				note: 'The membership number is printed on the archer’s federation card. It is required because the archer is not insured without it.',
				links: [{ label: 'Go to tournaments', href: '/turniere' }]
			},
			{
				id: 'voraussetzungen',
				icon: 'clipboard-check',
				title: 'Provisional or confirmed?',
				intro:
					'Some tournaments require a score sheet or a fee. In that case the registration is **provisional** at first.',
				points: [
					'**Score sheet:** Upload it during registration or later under **My registrations**. A photo (JPG, PNG, WebP) or a PDF of up to 10 MB is accepted. Please do not upload other personal documents.',
					'**Fee:** Transfer the amount using the payment reference from the e-mail. The bank details are in the announcement. Some tournaments collect the fee on site instead.',
					'**Final confirmation:** Once the organiser has checked everything, you receive an e-mail. Only then is the place certain.'
				],
				note: 'Mind the registration deadline: if something is still missing by then, the registration is rejected.'
			},
			{
				id: 'meine-anmeldungen',
				icon: 'list-check',
				title: 'View or cancel my registrations',
				steps: [
					'Open **My registrations**. If you are no longer signed in, request a new link with the same e-mail address.',
					'The list shows the state of each registration and what is still missing.',
					'To cancel, click the red cross and confirm. This is possible until the deadline, afterwards only through the organiser.',
					'After the tournament you can reach the results from here.'
				],
				links: [{ label: 'My registrations', href: '/melder' }]
			},
			{
				id: 'verein',
				icon: 'building-add',
				title: 'Register a club',
				intro:
					'For clubs that want to host tournaments. Whoever registers automatically becomes the club’s **sports director** (role “Sportleiter”).',
				only: 'registration',
				steps: [
					'Click **Register** at the top right.',
					'Choose a user name (lower case, no spaces), enter your e-mail address and set a password of at least 8 characters.',
					'Enter the club name, choose the region and enter the club number issued by your state federation.',
					'Submit the form. A short security check runs by itself.',
					'Sign in with user name and password. You then receive a 6-digit code by e-mail, which you enter as well.'
				],
				note: 'Is your club already in Ibis? Then do not register it again. Ask its sports director for an invitation instead.',
				links: [{ label: 'Register now', href: '/register' }]
			},
			{
				id: 'einladung',
				icon: 'envelope-open',
				title: 'I have received an invitation',
				steps: [
					'Open the link in the e-mail. It is valid for 7 days.',
					'Choose a user name and a password.',
					'Sign in. You are already assigned to the club as a sports director.'
				]
			},
			{
				id: 'passwort',
				icon: 'key',
				title: 'Forgot your password',
				intro:
					'This only concerns sports directors and administrators. If you register archers, you have no password and simply request a new sign-in link.',
				steps: [
					'On the login page, click **Forgot your password?**.',
					'Enter your user name or e-mail address and click **Request link**.',
					'Open the e-mail and click the link. The e-mail also contains your user name.',
					'Enter the new password twice and click **Save password**.',
					'Sign in again. You still need the 6-digit code as usual.'
				],
				note: 'The link is valid for one hour and works only once. You will be signed out on all other devices.',
				links: [{ label: 'Forgot your password', href: '/passwort-vergessen' }]
			},
			{
				id: 'fragen',
				icon: 'question-circle',
				title: 'Frequently asked questions',
				faq: [
					{
						q: 'The e-mail with the sign-in link does not arrive.',
						a: 'Check your spam folder and whether the address was spelled correctly. Then request a new link. After several attempts in a row you have to wait for up to an hour.'
					},
					{
						q: 'The link is invalid.',
						a: 'The link is valid for 30 minutes and only once. Simply request a new one.'
					},
					{
						q: 'Can I register several archers?',
						a: 'Yes. Add each archer once and register them one after the other. All of them appear under “My registrations”.'
					},
					{
						q: 'I cannot find the tournament in the list.',
						a: 'Some tournaments are not public, for example club championships. They can only be reached through the organiser’s link or QR code.'
					},
					{
						q: 'The class shown is not right.',
						a: 'Check the archer’s year of birth, gender and promotion under “My archers”. What counts is the age in the sport year, not on the day of the tournament. The sport year starts on 1 October.'
					},
					{
						q: 'I chose the wrong discipline.',
						a: 'Cancel the registration and register the archer again. This is possible until the deadline.'
					},
					{
						q: 'Who can see my data?',
						a: 'Public result lists only show name, club, class, result and rank. Membership number, year of birth and e-mail address are visible to the organiser only.'
					},
					{
						q: 'The 6-digit code for sports directors does not arrive.',
						a: 'Check your spam folder and then click “Send code again”. Only the latest code is valid, for 5 minutes. After three wrong entries you have to sign in again.'
					},
					{
						q: 'I am a sports director and can no longer access my e-mail address.',
						a: 'Please contact the administrator. Without e-mail you can receive neither a new password nor the sign-in code.'
					}
				]
			}
		]
	},
	management: {
		title: 'Help: tournaments and administration',
		intro:
			'This page guides you from creating a tournament to the result list and explains how to manage your club.',
		sections: [
			{
				id: 'ablauf',
				icon: 'map',
				title: 'Overview of the process',
				steps: [
					'Create the tournament and upload the announcement',
					'Publish the tournament and share the registration link',
					'Review registrations: score sheets and payments',
					'After the deadline, download the participant list as an Excel file',
					'Enter and release the results'
				],
				links: [{ label: 'Go to my tournaments', href: '/verwaltung/turniere' }]
			},
			{
				id: 'anlegen',
				icon: 'trophy',
				title: 'Create a tournament',
				steps: [
					'Open the administration area, then **Tournaments**, and create a new tournament.',
					'Drag the announcement PDF into the field on the left. Date, location and deadline are filled in from it.',
					'Compare the marked fields with the PDF and correct them if necessary. The automatic recognition can be wrong.',
					'Click **Create tournament**. The tournament is now a **draft** and not visible to anyone else.'
				],
				note: 'You can also create a tournament without a PDF and enter everything by hand.'
			},
			{
				id: 'einstellen',
				icon: 'sliders',
				title: 'Set classes, fees and requirements',
				intro: 'The settings are spread across tabs. **Save** always applies to all tabs.',
				points: [
					'**Classes & scoring:** All WSV classes are allowed. You can deselect some or create your own classes. Forwarding is switched on here as well.',
					'**Registration:** Decide whether the tournament is listed publicly, whether a score sheet is required and which fee applies. With 0 € the registration is free.',
					'**Mail texts:** Use the button at the top to adapt the automatic e-mails to registrants.'
				]
			},
			{
				id: 'veroeffentlichen',
				icon: 'megaphone',
				title: 'Publish and invite',
				steps: [
					'Open the **Overview** tab of the tournament. The checklist shows whether anything is missing.',
					'Click **Publish**. From now on archers can register until the deadline.',
					'Copy the registration link or download the QR code, for example for an e-mail, the club website or a notice.'
				],
				note: 'If a tournament has to be cancelled, click **Call off tournament**. Registrants are not notified automatically.'
			},
			{
				id: 'anmeldungen',
				icon: 'clipboard-check',
				title: 'Review registrations',
				intro: 'Open **Participants** at the top right of the tournament.',
				points: [
					'**Only to review** shows the registrations that need your attention.',
					'**Score sheet:** Open it, compare the details and choose **Accept** or **Reject**. If you reject it, the registrant receives your reason by e-mail.',
					'**Payment:** Once the money has arrived, click **Confirm payment**. Search for the registration number from the payment reference, for example A-0042.',
					'**Late entry:** Add archers yourself, even after the deadline. The registration is confirmed immediately.',
					'**Cancel:** Click the red cross next to the registration number and confirm.',
					'**Yellow hints** (“duplicate?” or a warning triangle) mean: please check name, year of birth or membership number.'
				],
				note: 'Review score sheets before the deadline. Afterwards you can no longer reject them. Registrations without a score sheet or confirmed payment are rejected automatically at the deadline.'
			},
			{
				id: 'excel',
				icon: 'file-earmark-excel',
				title: 'Use the participant list in Excel',
				steps: [
					'Open **Participants** in the tournament and click **Excel export**.',
					'Open the downloaded file in Excel or a similar program.',
					'For the target assignment use the columns **Scheibe** (target) and **Position** (A to D). **Auflage gemeinsam** tells you whether all archers on a target share one face.',
					'Before putting the list up, delete columns with personal data: membership number, year of birth, fee and e-mail.'
				],
				note: 'Download the list for the tournament day only when all registrations are final. Target numbers shift with every new registration or cancellation. Changes in the Excel file do not affect Ibis.'
			},
			{
				id: 'ergebnisse',
				icon: '123',
				title: 'Enter and release results',
				steps: [
					'Open **Results** at the top right of the tournament.',
					'Enter the scores. The Enter key jumps to the next archer.',
					'Anyone who was absent gets the status **did not start**. You can set all open ones with one click.',
					'Click **Save** and check the **Ranking** tab.',
					'Click **Release results**. The list is then public and locked.'
				],
				points: [
					'**Result list (Excel)** downloads all results including ranks.',
					'**Forwarding list (Excel)** contains all scored archers who asked to be forwarded. It is available only after the release.',
					'**Found a mistake?** Withdraw the release, correct the result and release it again.'
				],
				note: 'Results can be released only after the registration deadline and when no result is open. No results are entered for leagues.'
			},
			{
				id: 'verein',
				icon: 'building',
				title: 'Club and further sports directors',
				intro: 'Open the administration area, then **Clubs**.',
				points: [
					'**Club data and logo:** You maintain website, contact e-mail, description and logo yourself. Name, club number and region are changed by the administrator.',
					'**Invite sports directors:** Enter the e-mail address and send the invitation. The link is valid for 7 days. Anyone who already has an account is assigned immediately.',
					'**Mail texts:** Texts adapted here apply to all tournaments of the club.'
				],
				links: [{ label: 'Go to clubs', href: '/verwaltung/vereine' }]
			},
			{
				id: 'profil',
				icon: 'person-gear',
				title: 'Your own account',
				intro: 'Click your user name at the top right, then open your profile.',
				points: [
					'Change your e-mail address and password. If you forgot your password, use **Forgot your password?** on the login page.',
					'Use an authenticator app instead of the code by e-mail: set up TOTP and scan the QR code with the app.'
				],
				links: [{ label: 'Go to profile', href: '/profile' }]
			},
			{
				id: 'benutzer',
				icon: 'shield-lock',
				title: 'Users and roles (administrator)',
				only: 'admin',
				intro: 'Open the administration area, then the user administration.',
				points: [
					'**Create users** and give them roles. A sports director needs the role **Sportleiter** and must also be assigned to their club on the club page.',
					'**Block access:** Switch off **Active** instead of deleting the account.',
					'**Authenticator app lost:** Click **Reset TOTP** for the user. They will receive the code by e-mail again.',
					'Only the administrator can create and delete **clubs**. A club with tournaments cannot be deleted.'
				]
			},
			{
				id: 'fragen',
				icon: 'question-circle',
				title: 'Frequently asked questions',
				faq: [
					{
						q: 'Why can’t I delete the tournament?',
						a: 'There are registrations already. Call the tournament off instead, so the data is kept.'
					},
					{
						q: 'Why is “Publish” greyed out?',
						a: 'The checklist in the overview shows what is missing, for example an amount in the fee table. Click the entry to go to the right place.'
					},
					{
						q: 'Can I extend the deadline?',
						a: 'Yes, under “Basic data”. Registrations that were already rejected stay rejected. Those archers can register again.'
					},
					{
						q: 'What happens to unsaved changes?',
						a: '“Unsaved changes” appears at the bottom. Ibis asks before you leave the page. Only uploading and removing the announcement takes effect immediately.'
					},
					{
						q: 'How do I create a similar tournament again?',
						a: 'Create a new tournament. You can add your own classes from a template, as they are remembered for each club.'
					}
				]
			}
		]
	}
};
