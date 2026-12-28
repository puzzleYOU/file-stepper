import * as path from "node:path";
import * as vscode from "vscode";

import { findLinks, type Link } from "./links";
import { MANIFEST_NAME, Manifest } from "./manifest";

const FEATURES: vscode.DocumentSelector = { scheme: "file", pattern: "**/*.feature" };

interface LoadedManifest {
  root: vscode.Uri;
  manifest: Manifest;
}

export function activate(context: vscode.ExtensionContext) {
  const output = vscode.window.createOutputChannel("file-stepper");
  const diagnostics = vscode.languages.createDiagnosticCollection("file-stepper");
  const manifests = new ManifestCache(output);

  const linksOf = async (document: vscode.TextDocument) => {
    const loaded = await manifests.find(document.uri);
    if (loaded === undefined) {
      return [];
    }
    const featurePath = path
      .relative(loaded.root.fsPath, document.uri.fsPath)
      .split(path.sep)
      .join("/");
    try {
      return findLinks(document.getText(), featurePath, loaded.manifest).map(
        (link) => ({ link, target: vscode.Uri.joinPath(loaded.root, link.path) }),
      );
    } catch (error) {
      output.appendLine(`${document.uri.fsPath}: ${error}`);
      return [];
    }
  };

  const validate = async (document: vscode.TextDocument) => {
    if (!vscode.languages.match(FEATURES, document)) {
      return;
    }
    const missing: vscode.Diagnostic[] = [];
    for (const { link, target } of await linksOf(document)) {
      if (!(await exists(target))) {
        const diagnostic = new vscode.Diagnostic(
          rangeOf(link),
          `File not found: ${link.path}`,
          vscode.DiagnosticSeverity.Warning,
        );
        diagnostic.source = "file-stepper";
        missing.push(diagnostic);
      }
    }
    diagnostics.set(document.uri, missing);
  };

  const validateOpenDocuments = () =>
    vscode.workspace.textDocuments.forEach((document) => void validate(document));

  const watcher = vscode.workspace.createFileSystemWatcher(`**/${MANIFEST_NAME}`);
  const onManifestChange = () => {
    manifests.clear();
    validateOpenDocuments();
  };

  context.subscriptions.push(
    output,
    diagnostics,
    watcher,
    watcher.onDidChange(onManifestChange),
    watcher.onDidCreate(onManifestChange),
    watcher.onDidDelete(onManifestChange),
    vscode.languages.registerDocumentLinkProvider(FEATURES, {
      async provideDocumentLinks(document) {
        return (await linksOf(document)).map(({ link, target }) => {
          const documentLink = new vscode.DocumentLink(rangeOf(link), target);
          documentLink.tooltip = link.path;
          return documentLink;
        });
      },
    }),
    vscode.workspace.onDidOpenTextDocument(validate),
    vscode.workspace.onDidSaveTextDocument(validate),
    vscode.workspace.onDidChangeTextDocument(
      debouncePerDocument((event) => validate(event.document)),
    ),
    vscode.workspace.onDidCloseTextDocument((document) => diagnostics.delete(document.uri)),
    // Files appearing or disappearing change which links are missing.
    vscode.workspace.onDidCreateFiles(validateOpenDocuments),
    vscode.workspace.onDidDeleteFiles(validateOpenDocuments),
    vscode.workspace.onDidRenameFiles(validateOpenDocuments),
  );
  validateOpenDocuments();
}

export function deactivate() {}

/** Finds the manifest of a feature file in it or one of its parent directories. */
class ManifestCache {
  private readonly byDirectory = new Map<string, Promise<LoadedManifest | undefined>>();

  constructor(private readonly output: vscode.OutputChannel) {}

  clear() {
    this.byDirectory.clear();
  }

  find(document: vscode.Uri): Promise<LoadedManifest | undefined> {
    return this.findIn(vscode.Uri.joinPath(document, ".."));
  }

  private findIn(directory: vscode.Uri): Promise<LoadedManifest | undefined> {
    const key = directory.toString();
    let result = this.byDirectory.get(key);
    if (result === undefined) {
      result = this.load(directory);
      this.byDirectory.set(key, result);
    }
    return result;
  }

  private async load(directory: vscode.Uri): Promise<LoadedManifest | undefined> {
    const file = vscode.Uri.joinPath(directory, MANIFEST_NAME);
    if (await exists(file)) {
      try {
        const text = new TextDecoder().decode(await vscode.workspace.fs.readFile(file));
        return { root: directory, manifest: Manifest.parse(text) };
      } catch (error) {
        this.output.appendLine(`${file.fsPath}: ${error}`);
        return undefined;
      }
    }
    const parent = vscode.Uri.joinPath(directory, "..");
    if (parent.path === directory.path) {
      return undefined;
    }
    return this.findIn(parent);
  }
}

function rangeOf(link: Link): vscode.Range {
  return new vscode.Range(link.line, link.start, link.line, link.end);
}

async function exists(uri: vscode.Uri): Promise<boolean> {
  try {
    await vscode.workspace.fs.stat(uri);
    return true;
  } catch {
    return false;
  }
}

function debouncePerDocument(
  callback: (event: vscode.TextDocumentChangeEvent) => unknown,
  delay = 300,
): (event: vscode.TextDocumentChangeEvent) => void {
  const timeouts = new Map<string, NodeJS.Timeout>();
  return (event) => {
    const key = event.document.uri.toString();
    clearTimeout(timeouts.get(key));
    timeouts.set(
      key,
      setTimeout(() => {
        timeouts.delete(key);
        callback(event);
      }, delay),
    );
  };
}
