# Market Fieldnotes

## Working in this repository

- Lead with the result. Keep routine updates and handoffs brief. Explain consequential decisions, uncertainty and anything you could not verify.
- Check existing features and tools first. Use the simplest approach that fully meets the request. Keep changes focused and avoid adding dependencies or automation without a clear benefit.
- When the reader wants hands-on practice, guide them through the steps and leave them in control.

## Preparing a briefing

- Prepare editions on request. Use the reader's local request date unless they specify another date.
- Read [the editorial guide](Fieldnotes/EDITORIAL.md) before writing or revising stories. Keep detailed writing standards in that file.
- Check `Fieldnotes/feedback/` for new exports when available. Use the latest vote per article and read comments in context. A criticism of the writing alone says little about interest in the subject.
- Write briefings in English. For research, search in English even when the question is in Chinese. Prioritize original reporting, primary documents and relevant English-language sources. Use Chinese-language web sources when requested.
- Read each source in full and retain its link. Flag access gaps. Make clear which claims are reported facts, attributed forecasts or your own inferences. Consider evidence that challenges the main interpretation.
- Put readability ahead of compression. Explain who acted, why and what followed. When the story moves to another market or time period, explain the connection. Keep the history, quotations and comparable figures that help readers judge the evidence. Include units and time periods. Avoid generic conclusions and unsolicited investment advice.

## Updating the dashboard

- Update `Fieldnotes/news_dashboard.html` in place. Preserve earlier editions and published stories unless a revision is requested. Keep existing storage keys and article identifiers stable so reading progress and feedback survive updates.
- Before delivery, compare new stories with their sources. Check that each selected story appears once, links match, date and article navigation work, feedback can be recorded and exported, and any graphics render legibly. Test with isolated browser storage to protect existing reader data.
- Keep temporary files and raw reader feedback out of commits. Review the diff and remove temporary files created for the task.
