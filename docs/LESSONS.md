# Lessons log

Mistakes in generated documents or runs, and the rule that prevents each. Read before building any application. Add your own with `/compare`. The entries below came from real use of this tool.

## Documents and ATS
- The contact line is plain text. Icon commands can leak their alt text into the extracted phone number.
- Use a plain bullet character; fancy bullets can extract as emoji.
- No page counter; delete aux files and compile twice.
- 10pt letterpaper. Fill space with real bullets, never a bigger font.
- A header that wraps loses information: keep the letter header to email, phone and LinkedIn.
- Check the text layer with `pypdf` and also read the PDF by eye.

## Content
- Only claims your profile supports, with your own precise wording. A number needs a source in your records.
- Name metrics precisely. A custom metric is not a "benchmark".
- When you remove a project, remove the skills only it showed.
- Keep your strongest quantified result on every CV.
- Mirror the posting's title words when truthful.
- Name the biggest requirement you do not meet and give the evidence you do have.
- No claims about the employer's staff, no filler closer, no restating the posting.

## Search and applying
- A LinkedIn date can be a repost date. Confirm the original date on the employer's job board before building anything.
- Attempt every source in one run; a failed source is reported with its reason, never silently skipped.
- Personal Outlook mailboxes need `outlook.live.com` compose links, and attachments must be added by hand or in the compose window.
- Read every option of a work-authorization or sponsorship dropdown before choosing. "Now" and "in the future" are often separate choices.
